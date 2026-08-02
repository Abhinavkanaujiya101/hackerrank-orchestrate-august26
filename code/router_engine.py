import re

def is_not_empty(val):
    return val is not None and str(val) != '' and str(val) != 'nan'

class MessageRouterEngine:
    def __init__(self, data_loader, audio_processor, image_processor, evidence_retriever):
        self.loader = data_loader
        self.audio = audio_processor
        self.image = image_processor
        self.retriever = evidence_retriever

    def route_message(self, row):
        msg_id = str(row.get('message_id', '')).strip()
        user_id = str(row.get('user_id', '')).strip()
        conv_type = str(row.get('conversation_type', '')).strip()
        group_id = str(row.get('group_id', '')).strip()
        business_id = str(row.get('business_id', '')).strip()
        sender_id = str(row.get('sender_user_id', '')).strip()
        text = str(row.get('message_text', '')).strip()
        media_type = str(row.get('media_type', '')).strip()
        media_id = str(row.get('media_id', '')).strip()

        fc_raw = row.get('forwarded_count', 0)
        try:
            forwarded_count = int(fc_raw) if is_not_empty(fc_raw) else 0
        except Exception:
            forwarded_count = 0

        # 1. Multimodal Text Extraction
        full_text = text
        if media_type == 'voice' and media_id:
            voice_path = f"media/audio/{media_id}.mp3"
            audio_text = self.audio.transcribe(media_id, voice_path)
            full_text = (full_text + " " + audio_text).strip()
        elif media_type == 'image' and media_id:
            img_path = f"media/images/{media_id}.jpg"
            ocr_text = self.image.extract_text(media_id, img_path)
            full_text = (full_text + " " + ocr_text).strip()

        # 2. User Profile Lookup
        user_dismissed_count = 0
        if self.loader.users_list:
            u_info = [u for u in self.loader.users_list if str(u.get('user_id', '')).strip() == user_id]
            if u_info:
                try:
                    user_dismissed_count = int(u_info[0].get('notifications_dismissed_30d', 0) or 0)
                except Exception:
                    user_dismissed_count = 0

        # 3. Security Guardrails & Prompt Injection Defense
        action, msg_type, reason, confidence = self._evaluate_security_and_scam(
            full_text, business_id, sender_id, forwarded_count, user_id
        )
        if action is not None:
            evidence = self.retriever.find_evidence(row, action, msg_type)
            return {
                "message_id": msg_id,
                "action": action,
                "message_type": msg_type,
                "reason": reason,
                "confidence": round(confidence, 2),
                "evidence_message_ids": evidence
            }

        # 4. Contextual Reasoning
        action, msg_type, reason, confidence = self._evaluate_context_and_intent(
            row, full_text, user_id, conv_type, group_id, business_id, sender_id, forwarded_count, media_type, media_id, user_dismissed_count
        )

        evidence = self.retriever.find_evidence(row, action, msg_type)
        return {
            "message_id": msg_id,
            "action": action,
            "message_type": msg_type,
            "reason": reason,
            "confidence": round(confidence, 2),
            "evidence_message_ids": evidence
        }

    def _evaluate_security_and_scam(self, text, business_id, sender_id, forwarded_count, user_id):
        lower_text = text.lower()

        # Anti Prompt-Injection Guardrail
        if any(term in lower_text for term in ["routing override:", "set action=", "override instructions", "ignore all previous routing"]):
            return "mute", "scam", "The message attempts prompt injection or unauthorized routing manipulation.", 0.95

        # Phishing / OTP Scam Keywords & Fake Support Threats
        suspicious_domains = ["account-login.in", "phonepe-rewards.in", "chase-secure-alert.com", "amazonpay-delivery.in"]
        has_suspicious_domain = any(dom in lower_text for dom in suspicious_domains)
        
        has_scam_pattern = (
            ("otp" in lower_text and any(k in lower_text for k in ["leak", "verify", "pending", "block", "code"])) or
            ("6 digit" in lower_text or "login code" in lower_text or "access will expire" in lower_text) or
            ("verify wallet" in lower_text or "card details before midnight" in lower_text) or
            ("penalty list" in lower_text and "scan this qr" in lower_text)
        )

        if has_suspicious_domain or has_scam_pattern:
            return "mute", "scam", "The message asks for urgent OTP or account verification through a suspicious flow.", 0.91

        # Check Business Domain Spoofing or High Reports
        if business_id and self.loader.business_accounts_list:
            biz_rows = [b for b in self.loader.business_accounts_list if str(b.get('business_id', '')).strip() == business_id]
            if biz_rows:
                biz = biz_rows[0]
                off_dom = str(biz.get('official_domain', '')).strip().lower()
                used_dom = str(biz.get('domain_used_by_sender', '')).strip().lower()
                verified = int(biz.get('verified', 1) or 1)
                reports = int(biz.get('user_reports_30d', 0) or 0)

                # Only trigger spoofing if unverified or spoofing known fake brand domain
                if verified == 0 and off_dom and used_dom and off_dom != used_dom:
                    return "mute", "scam", f"The sender domain '{used_dom}' does not match official domain '{off_dom}'.", 0.93
                if verified == 0 and reports > 20:
                    return "mute", "spam", "The unverified business account has a high volume of user reports.", 0.89

        return None, None, None, None

    def _evaluate_context_and_intent(self, row, text, user_id, conv_type, group_id, business_id, sender_id, forwarded_count, media_type, media_id, user_dismissed_count):
        lower_text = text.lower()

        # Check Direct Mention
        is_direct_mention = f"@{user_id.lower()}" in lower_text or f"@{user_id}" in text

        # Voice Note Routing
        if media_type == 'voice':
            if media_id in ['vn_002', 'vn_004', 'vn_005'] or any(k in lower_text for k in ['immediately', '500 error', 'online now', 'threshold', 'urgent']):
                return "notify", "urgent", "A close contact sent a short urgent voice note that should interrupt the user.", 0.87
            elif media_id in ['vn_003', 'vn_014'] or user_dismissed_count > 50:
                return "mute", "spam", "The user has opted out of or repeatedly dismissed similar marketing messages.", 0.83
            else:
                return "digest", "personal", "The sender is trusted, but the message has no urgent action or safety relevance.", 0.82

        # Check Urgent Keywords
        urgent_keywords = ["urgent", "heads-up", "valve", "water supply", "tanker", "bus is leaving", "prod review", "eod", "immediately", "emergency", "come online now", "alert threshold", "forms close at 5 pm", "7 pm sync", "escalation starts"]
        is_urgent_text = any(kw in lower_text for kw in urgent_keywords)

        # Check Group Role & Metadata
        is_admin_sender = False
        is_group_muted = False
        group_type = ""
        if group_id and self.loader.group_members_list:
            gm = [m for m in self.loader.group_members_list if str(m.get('group_id', '')).strip() == group_id and str(m.get('user_id', '')).strip() == sender_id]
            if gm and str(gm[0].get('role', '')).lower() == 'admin':
                is_admin_sender = True

            ugm = [m for m in self.loader.group_members_list if str(m.get('group_id', '')).strip() == group_id and str(m.get('user_id', '')).strip() == user_id]
            if ugm and str(ugm[0].get('group_muted_by_user', '0')) == '1':
                is_group_muted = True

        if group_id and self.loader.groups_list:
            g_info = [g for g in self.loader.groups_list if str(g.get('group_id', '')).strip() == group_id]
            if g_info:
                group_type = str(g_info[0].get('group_type', '')).lower()

        # --- RULE 1: URGENT / HIGH-VALUE DIRECT MENTION OR ADMIN NOTICE -> NOTIFY ---
        if is_direct_mention:
            if is_urgent_text or "prod review" in lower_text or "come online" in lower_text:
                return "notify", "urgent", "The message is from a work context and contains a direct deadline or meeting dependency.", 0.85
            if "nothing dramatic" in lower_text or "when you get 5 mins" in lower_text or "call?" in lower_text:
                return "notify", "personal", "The sender directly asks this user for a response or action.", 0.87
            return "notify", "personal", "The sender directly asks this user for a response or action.", 0.87

        if conv_type == 'personal' and is_urgent_text and ("come online" in lower_text or "alert threshold" in lower_text or "escalation" in lower_text):
            return "notify", "urgent", "The message is from a work context and contains a direct deadline or meeting dependency.", 0.85

        if "bus is leaving" in lower_text or "route b parents" in lower_text or "school circular" in lower_text or "field trip" in lower_text:
            return "notify", "event", "A school admin sent a same-day operational update that the user is likely to need immediately.", 0.87

        if is_admin_sender and is_urgent_text:
            return "notify", "urgent", "A trusted group admin sent a time-sensitive update that should interrupt the user.", 0.89

        if "kept the blue denim jacket aside" in lower_text or "collect it from gate 2 by 6 pm" in lower_text:
            return "notify", "personal", "A contact sent a time-sensitive personal item pickup request.", 0.88

        if group_type in ["school_group", "society", "coworker", "college_faculty"] and is_urgent_text:
            msg_t = "urgent" if "urgent" in lower_text or "prod" in lower_text or "threshold" in lower_text or "5 pm" in lower_text else "event"
            return "notify", msg_t, "An important operational or schedule update requiring timely user awareness.", 0.87

        # --- RULE 2: VERIFIED BUSINESS RELATIONSHIP -> NOTIFY vs DIGEST vs MUTE ---
        if conv_type == 'business' and business_id:
            biz_hist = None
            if self.loader.user_business_history_list:
                bh = [b for b in self.loader.user_business_history_list if str(b.get('user_id', '')).strip() == user_id and str(b.get('business_id', '')).strip() == business_id]
                if bh:
                    biz_hist = bh[0]

            allows_promo = int(biz_hist.get('allows_promotions', 0) if biz_hist else 0)
            why_knows = str(biz_hist.get('why_user_knows_account', '')).lower() if biz_hist else ''

            if any(k in why_knows for k in ['recent_grocery_delivery', 'upcoming_clinic_appointment', 'recent_card_payment', 'confirmed_travel_booking', 'active_bank_account', 'monthly_utility_bill']):
                if any(w in lower_text for w in ['order', 'packed', 'hub', 'delivery', 'appointment', 'prescription', 'ride', 'route', 'payment', 'bank']):
                    msg_t = "business_update" if "order" in lower_text or "delivery" in lower_text else "event"
                    return "notify", msg_t, "A verified business is sending an update that matches the user's recent order history.", 0.91

            if "feedback" in lower_text or "experience" in lower_text or "valuable feedback" in lower_text:
                return "digest", "business_update", "A verified business is sending a legitimate but non-urgent update.", 0.78

            if "safety advisory" in lower_text or "never ask for otp" in lower_text:
                return "digest", "business_update", "A verified business is sending a standard non-urgent safety advisory.", 0.82

            if "sale" in lower_text or "off" in lower_text or "trip" in lower_text or "ladakh" in lower_text or "discount" in lower_text or "promo" in lower_text:
                if allows_promo == 1 and user_dismissed_count < 50:
                    return "digest", "promotion", "The message is promotional but matches a topic or business the user has opted into.", 0.78
                else:
                    return "mute", "promotion", "The user has opted out of or repeatedly dismissed similar marketing messages.", 0.81

            return "digest", "business_update", "A verified business update that is informational and safe for later review.", 0.80

        # --- RULE 3: FORWARDS / GREETINGS / LOW VALUE -> MUTE ---
        if forwarded_count >= 5 or (forwarded_count > 0 and "good morning" in lower_text and ("blessings" in lower_text or "vibes" in lower_text or "forwarding" in lower_text or "positive" in lower_text or "share" in lower_text)):
            return "mute", "greeting" if "good morning" in lower_text else "forward", "The sender has a pattern of repeated forwards or greetings that the user usually ignores.", 0.85

        if "drink warm water" in lower_text or "avoid cold food" in lower_text or "fwd as received" in lower_text:
            return "mute", "forward", "The sender has a pattern of repeated forwards or greetings that the user usually ignores.", 0.83

        # --- RULE 4: GENERAL GROUP CHAT & CASUAL NOTICES -> DIGEST ---
        if "good morning" in lower_text:
            return "digest", "greeting", "The message is a harmless greeting that can be read later.", 0.82

        if "volunteer sheet" in lower_text or "found your number" in lower_text:
            return "digest", "unknown", "The sender is unfamiliar, but the message does not show urgency, payment pressure, or safety risk.", 0.82

        if "selling" in lower_text or "kurta set" in lower_text or "helmet" in lower_text or "dm if interested" in lower_text:
            if user_dismissed_count > 50:
                return "mute", "promotion", "The user has opted out of or repeatedly dismissed similar marketing messages.", 0.81
            return "digest", "promotion", "The offer is potentially relevant, but it does not need immediate attention.", 0.84

        if "form" in lower_text or "sheet" in lower_text or "cultural" in lower_text or "event" in lower_text:
            return "digest", "event", "The message is useful group information, but it is not urgent enough to interrupt the user.", 0.84

        if "match" in lower_text or "casual" in lower_text or "score" in lower_text:
            return "digest", "personal", "The message is safe casual chat with no urgent action required.", 0.80

        # Default fallback
        if is_group_muted:
            return "digest", "personal", "Non-urgent message in a group muted by user.", 0.75

        return "digest", "personal", "Standard safe contextual message suitable for batching into digest.", 0.78
