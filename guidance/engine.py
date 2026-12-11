import json
from pathlib import Path

FLOWS = json.loads(Path(__file__).with_name("flows.json").read_text(encoding="utf-8"))


def resolve(run):
    flow = FLOWS[run.scenario]
    if run.flow_version != flow["version"]:
        raise ValueError(
            "Phiên dùng phiên bản hướng dẫn cũ. Chọn lại tình huống để tiếp tục."
        )
    key = flow["start"]
    history = []
    for entry in run.answers:
        node = flow["nodes"][key]
        if entry.get("node") != key:
            raise ValueError("Chuỗi câu trả lời không hợp lệ.")
        choice = next(
            (c for c in node["options"] if c["value"] == entry.get("choice")), None
        )
        if choice is None:
            raise ValueError("Lựa chọn đã lưu không hợp lệ.")
        history.append({"title": node["title"], "answer": choice["label"]})
        key = choice["next"]
    return flow, key, flow["nodes"][key], history
