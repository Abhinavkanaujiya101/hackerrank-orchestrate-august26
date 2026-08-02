import os
import sys
import csv

from data_loader import DataLoader
from audio_processor import AudioProcessor
from image_processor import ImageProcessor
from evidence_retriever import EvidenceRetriever
from router_engine import MessageRouterEngine

def run_pipeline():
    print("=" * 60)
    print("   HackerRank Orchestrate - WhatsApp Message Notification Router   ")
    print("=" * 60)

    dataset_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../dataset"))
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

    print(f"\n[1/4] Loading context datasets from: {dataset_dir}")
    loader = DataLoader(dataset_dir=dataset_dir)
    audio = AudioProcessor(dataset_dir=dataset_dir)
    image = ImageProcessor(dataset_dir=dataset_dir)
    retriever = EvidenceRetriever(loader.message_history_list, loader.message_events_list)
    router = MessageRouterEngine(loader, audio, image, retriever)

    target_rows = loader.load_target_messages("messages.csv")
    total_messages = len(target_rows)
    print(f"[2/4] Loaded target dataset 'messages.csv' containing {total_messages} messages.")

    print(f"[3/4] Processing multimodal inputs and running routing decision engine...")
    results = []
    for row in target_rows:
        pred = router.route_message(row)
        results.append(pred)

    req_cols = ['message_id', 'action', 'message_type', 'reason', 'confidence', 'evidence_message_ids']

    output_path_dataset = os.path.join(dataset_dir, "output.csv")
    output_path_root = os.path.join(root_dir, "output.csv")

    def _write_csv(path):
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=req_cols)
            writer.writeheader()
            for r in results:
                writer.writerow(r)

    _write_csv(output_path_dataset)
    _write_csv(output_path_root)

    print(f"[4/4] Output successfully exported to:")
    print(f"      - {output_path_dataset}")
    print(f"      - {output_path_root}")

    # Integrity Assertions
    assert len(results) == total_messages, f"Row count mismatch: expected {total_messages}, got {len(results)}"
    valid_actions = {'notify', 'digest', 'mute'}
    for r in results:
        assert r['action'] in valid_actions, f"Invalid action value: {r['action']}"
        assert 0.0 <= float(r['confidence']) <= 1.0, f"Invalid confidence: {r['confidence']}"

    print("\n" + "=" * 60)
    print("  Pipeline Completed Successfully!")
    print(f"  Total Predictions Exported: {len(results)}")
    print("=" * 60)

if __name__ == "__main__":
    run_pipeline()
