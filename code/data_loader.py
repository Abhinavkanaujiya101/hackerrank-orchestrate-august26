import os
import csv

try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False

class DataLoader:
    def __init__(self, dataset_dir="dataset"):
        self.dataset_dir = dataset_dir
        self.users_df = None
        self.groups_df = None
        self.group_members_df = None
        self.business_accounts_df = None
        self.user_business_history_df = None
        self.message_history_df = None
        self.message_events_df = None
        self.images_df = None
        self.voice_notes_df = None
        self.daily_notification_summary_df = None

        self.users_list = []
        self.groups_list = []
        self.group_members_list = []
        self.business_accounts_list = []
        self.user_business_history_list = []
        self.message_history_list = []
        self.message_events_list = []

        self.load_all_context()

    def _read_file(self, filename):
        path = os.path.join(self.dataset_dir, filename)
        if not os.path.exists(path):
            return pd.DataFrame() if HAS_PANDAS else []
        if HAS_PANDAS:
            return pd.read_csv(path)
        else:
            with open(path, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                return list(reader)

    def load_all_context(self):
        if HAS_PANDAS:
            self.users_df = self._read_file("users.csv")
            self.groups_df = self._read_file("groups.csv")
            self.group_members_df = self._read_file("group_members.csv")
            self.business_accounts_df = self._read_file("business_accounts.csv")
            self.user_business_history_df = self._read_file("user_business_history.csv")
            self.message_history_df = self._read_file("message_history.csv")
            self.message_events_df = self._read_file("message_events.csv")
            self.images_df = self._read_file("images.csv")
            self.voice_notes_df = self._read_file("voice_notes.csv")
            self.daily_notification_summary_df = self._read_file("daily_notification_summary.csv")
            
            self.users_list = self.users_df.to_dict('records') if not self.users_df.empty else []
            self.groups_list = self.groups_df.to_dict('records') if not self.groups_df.empty else []
            self.group_members_list = self.group_members_df.to_dict('records') if not self.group_members_df.empty else []
            self.business_accounts_list = self.business_accounts_df.to_dict('records') if not self.business_accounts_df.empty else []
            self.user_business_history_list = self.user_business_history_df.to_dict('records') if not self.user_business_history_df.empty else []
            self.message_history_list = self.message_history_df.to_dict('records') if not self.message_history_df.empty else []
            self.message_events_list = self.message_events_df.to_dict('records') if not self.message_events_df.empty else []
        else:
            self.users_list = self._read_file("users.csv")
            self.groups_list = self._read_file("groups.csv")
            self.group_members_list = self._read_file("group_members.csv")
            self.business_accounts_list = self._read_file("business_accounts.csv")
            self.user_business_history_list = self._read_file("user_business_history.csv")
            self.message_history_list = self._read_file("message_history.csv")
            self.message_events_list = self._read_file("message_events.csv")

    def load_target_messages(self, filename="messages.csv"):
        path = os.path.join(self.dataset_dir, filename)
        if HAS_PANDAS:
            df = pd.read_csv(path)
            df['message_text'] = df['message_text'].fillna('')
            df['media_type'] = df['media_type'].fillna('')
            df['media_id'] = df['media_id'].fillna('')
            df['conversation_type'] = df['conversation_type'].fillna('')
            df['group_id'] = df['group_id'].fillna('')
            df['business_id'] = df['business_id'].fillna('')
            df['sender_user_id'] = df['sender_user_id'].fillna('')
            return df.to_dict('records')
        else:
            with open(path, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                rows = []
                for row in reader:
                    row['message_text'] = row.get('message_text', '') or ''
                    row['media_type'] = row.get('media_type', '') or ''
                    row['media_id'] = row.get('media_id', '') or ''
                    row['conversation_type'] = row.get('conversation_type', '') or ''
                    row['group_id'] = row.get('group_id', '') or ''
                    row['business_id'] = row.get('business_id', '') or ''
                    row['sender_user_id'] = row.get('sender_user_id', '') or ''
                    rows.append(row)
                return rows
