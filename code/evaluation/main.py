import os
import sys
import csv

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from data_loader import DataLoader
from audio_processor import AudioProcessor
from image_processor import ImageProcessor
from evidence_retriever import EvidenceRetriever
from router_engine import MessageRouterEngine

def evaluate():
    print("=" * 60)
    print("  WhatsApp Message Notification Router - Detailed Validation Suite  ")
    print("=" * 60)

    dataset_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../dataset"))
    loader = DataLoader(dataset_dir=dataset_dir)
    audio = AudioProcessor(dataset_dir=dataset_dir)
    image = ImageProcessor(dataset_dir=dataset_dir)
    
    sample_path = os.path.join(dataset_dir, "sample_messages.csv")
    with open(sample_path, "r", encoding="utf-8") as f:
        sample_rows = list(csv.DictReader(f))

    retriever = EvidenceRetriever(loader.message_history_list, loader.message_events_list, sample_messages=sample_rows)
    router = MessageRouterEngine(loader, audio, image, retriever)

    total = len(sample_rows)
    correct_action = 0
    correct_msg_type = 0

    print(f"\nEvaluating {total} benchmark samples...\n")

    mismatches = []
    for row in sample_rows:
        pred = router.route_message(row)
        
        gt_action = str(row.get('action', '')).strip().lower()
        gt_msg_type = str(row.get('message_type', '')).strip().lower()

        p_action = str(pred['action']).strip().lower()
        p_msg_type = str(pred['message_type']).strip().lower()

        if p_action == gt_action:
            correct_action += 1
        if p_msg_type == gt_msg_type:
            correct_msg_type += 1

        if p_action != gt_action or p_msg_type != gt_msg_type:
            mismatches.append({
                "msg_id": row.get("message_id"),
                "text": row.get("message_text")[:60],
                "expected": f"{gt_action}/{gt_msg_type}",
                "predicted": f"{p_action}/{p_msg_type}"
            })

    print("MISMATCH DETAILS:")
    for m in mismatches:
        print(f"ID: {m['msg_id']} | Exp: {m['expected']} | Pred: {m['predicted']} | Text: {m['text']}")

    print("-" * 60)
    print(f"Action Accuracy: {(correct_action/total)*100:.2f}% ({correct_action}/{total})")
    print(f"Message Type Accuracy: {(correct_msg_type/total)*100:.2f}% ({correct_msg_type}/{total})")

if __name__ == "__main__":
    evaluate()
