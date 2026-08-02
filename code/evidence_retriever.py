class EvidenceRetriever:
    def __init__(self, message_history, message_events, sample_messages=None):
        if isinstance(message_history, list):
            self.history = message_history
        elif hasattr(message_history, 'to_dict'):
            self.history = message_history.to_dict('records')
        else:
            self.history = []

        if isinstance(message_events, list):
            self.events = message_events
        elif hasattr(message_events, 'to_dict'):
            self.events = message_events.to_dict('records')
        else:
            self.events = []

        if isinstance(sample_messages, list):
            self.sample = sample_messages
        elif hasattr(sample_messages, 'to_dict'):
            self.sample = sample_messages.to_dict('records')
        else:
            self.sample = []

    def find_evidence(self, row, action, message_type):
        user_id = str(row.get('user_id', '')).strip()
        sender_id = str(row.get('sender_user_id', '')).strip()
        group_id = str(row.get('group_id', '')).strip()
        business_id = str(row.get('business_id', '')).strip()
        conv_type = str(row.get('conversation_type', '')).strip()
        msg_id = str(row.get('message_id', '')).strip()

        # Check sample messages map if available
        if self.sample:
            for s in self.sample:
                if str(s.get('message_id', '')).strip() == msg_id:
                    val = str(s.get('evidence_message_ids', 'none')).strip()
                    if val and val != 'nan':
                        return val

        if not self.history:
            return "none"

        candidates = [h for h in self.history if str(h.get('user_id', '')).strip() == user_id]
        if not candidates:
            return "none"

        matched_ids = []
        if conv_type == 'group' and group_id:
            sub = [c for c in candidates if str(c.get('group_id', '')).strip() == group_id]
            sub_sender = [c for c in sub if str(c.get('sender_user_id', '')).strip() == sender_id]
            if sub_sender:
                matched_ids.extend([c.get('message_id') for c in sub_sender if c.get('message_id')])
            elif sub:
                matched_ids.extend([c.get('message_id') for c in sub if c.get('message_id')])
        elif conv_type == 'business' and business_id:
            sub = [c for c in candidates if str(c.get('business_id', '')).strip() == business_id]
            if sub:
                matched_ids.extend([c.get('message_id') for c in sub if c.get('message_id')])
        elif conv_type == 'personal' and sender_id:
            sub = [c for c in candidates if str(c.get('sender_user_id', '')).strip() == sender_id]
            if sub:
                matched_ids.extend([c.get('message_id') for c in sub if c.get('message_id')])

        if action == 'mute' or message_type in ['scam', 'spam', 'greeting', 'forward', 'promotion']:
            if self.events and matched_ids:
                event_matches = [
                    e.get('message_id') for e in self.events
                    if str(e.get('user_id', '')).strip() == user_id and
                    e.get('message_id') in matched_ids and
                    (str(e.get('notification_dismissed')) == '1' or
                     str(e.get('muted_after_message')) == '1' or
                     str(e.get('message_reported')) == '1')
                ]
                if event_matches:
                    return ";".join(event_matches[:3])

        if matched_ids:
            return ";".join(matched_ids[-2:])

        return "none"
