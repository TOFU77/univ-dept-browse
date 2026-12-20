import json

with open(__import__("os").path.join(__import__("os").path.dirname(__file__),"..","data","taxonomy","kakenhi_full_tree.json"), "r", encoding="utf-8") as f:
    data = json.load(f)

nodes = data["nodes"]

def get_parents(node_id):
    return [nodes[pid] for pid in nodes[node_id]["parent_ids"]]

def get_children(node_id):
    return [nodes[cid] for cid in nodes[node_id]["children_ids"]]

def get_siblings(node_id, include_self=False):
    siblings = {}
    for pid in nodes[node_id]["parent_ids"]:
        for cid in nodes[pid]["children_ids"]:
            if include_self or cid != node_id:
                siblings[cid] = nodes[cid]
    return list(siblings.values())

# 例：複数中区分にまたがる「90030 認知科学関連」を探索
target = "S_90030"
print("対象:", nodes[target]["name"])
print("親（中区分）:", [p["id"] for p in get_parents(target)])
print("兄弟数:", len(get_siblings(target)))
