import json
import os
import re
import xml.etree.ElementTree as ET

from plays import DATA_DIR, PLAYS, WORKS_DIR

NS = {
    "tei": "http://www.tei-c.org/ns/1.0",
    "his": "http://www.example.org/ns/HIS",
}
XML_ID = "{http://www.w3.org/XML/1998/namespace}id"
SKIP = ("ref", "pb", "fw")


def local(el):
    return el.tag.split("}")[-1]


def clean(text):
    text = re.sub(r"‐\s*", "", text)
    return " ".join(text.split())


def pick_reading(children, witness):
    for rdg in children:
        if witness and witness in (rdg.get("wit") or "").split():
            return rdg
    return children[0]


def get_text(el, witness):
    name = local(el)
    if name in SKIP:
        return ""
    if name == "app":
        children = list(el)
        if not children:
            return ""
        return get_text(pick_reading(children, witness), witness)
    parts = [el.text or ""]
    for child in el:
        parts.append(get_text(child, witness))
        parts.append(child.tail or "")
    return "".join(parts)


def extract_p(paragraph, witness):
    parts = [paragraph.text or ""]
    stage = []
    for child in paragraph:
        name = local(child)
        if name in ("stage", "hisStage"):
            stage.append(clean(get_text(child, witness)))
        elif name in SKIP:
            pass
        else:
            parts.append(get_text(child, witness))
        parts.append(child.tail or "")
    return clean("".join(parts)), " ".join(stage)


def extract_dialogue(speech, witness):
    speeches = []
    stages = []
    for child in speech:
        name = local(child)
        if name == "p":
            dialogue, stage = extract_p(child, witness)
            speeches.append(dialogue)
            stages.append(stage)
        elif name == "spOpener":
            for sub in child:
                if local(sub) == "hisStage":
                    stages.append(clean(get_text(sub, witness)))
        elif name in ("hisStage", "stage"):
            stages.append(clean(get_text(child, witness)))
    lines = "".join(speeches)
    lines = re.sub(r"‐\s*", "", lines)
    return clean(" ".join(lines.split())), clean(" ".join(stages))


def normalize_who(who, fix):
    who = " ".join(who.strip().lstrip("#").split())
    return fix.get(who, who)


def speaker_label(speech, witness):
    names = []
    for el in speech.iter():
        if local(el) == "speaker":
            names.append(" ".join(clean(get_text(el, witness)).split()))
    return " OG ".join(n.upper() for n in names if n)


def find_file(works, name):
    key = re.sub(r"\W+", "", name.lower())
    for f in os.listdir(works):
        if re.sub(r"\W+", "", f.lower()) == key:
            return os.path.join(works, f)
    raise FileNotFoundError(f"{name} not found in {works}")


def parse_side(path, lang, cfg):
    root = ET.parse(path).getroot()
    body = root.find("tei:text/tei:body", NS)
    speech_tag, stage_tag = ("hisSp", "hisStage") if lang == "NO" else ("sp", "stage")
    witness = cfg["witness"]
    fix = cfg["en_who"] if lang == "EN" else {}
    speeches = []
    scene_stages = []
    for act in body.findall("tei:div[@type='act']", NS):
        number = act.get("n")
        idx = 0
        for child in act:
            name = local(child)
            if name == stage_tag:
                scene_stages.append({
                    "act": number,
                    "after_speech": idx,
                    "text": clean(get_text(child, witness)),
                })
            elif name == speech_tag:
                idx += 1
                text, stage = extract_dialogue(child, witness)
                raw_who = child.get("who") or speaker_label(child, witness)
                speeches.append({
                    "act": number,
                    "idx": idx,
                    "who": normalize_who(raw_who, fix),
                    "text": text,
                    "stage": stage,
                })
    return speeches, scene_stages


def parse_cast(path, witness):
    root = ET.parse(path).getroot()
    items = []
    for item in root.findall(".//tei:castItem", NS):
        item_id = item.get(XML_ID) or (item.get("sameAs") or "").lstrip("#")
        role = item.find("tei:role", NS)
        desc = item.find("tei:roleDesc", NS)
        items.append({
            "id": item_id,
            "role": clean(get_text(role, witness)).strip(" ,.") if role is not None else "",
            "desc": clean(get_text(desc, witness)).strip(" ,.") if desc is not None else "",
        })
    return items


def save_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def parse_play(code, works=WORKS_DIR, data=DATA_DIR):
    cfg = PLAYS[code]
    out = os.path.join(data, code)
    for lang, key in (("NO", "no_file"), ("EN", "en_file")):
        path = find_file(works, cfg[key])
        speeches, scene_stages = parse_side(path, lang, cfg)
        low = lang.lower()
        save_json(os.path.join(out, f"{low}_speeches.json"), speeches)
        save_json(os.path.join(out, f"{low}_scene_stages.json"), scene_stages)
        save_json(os.path.join(out, f"{low}_cast.json"), parse_cast(path, cfg["witness"]))
        print(code, lang, len(speeches), "speeches,", len(scene_stages), "scene stages")


if __name__ == "__main__":
    import sys
    for code in sys.argv[1:] or PLAYS:
        parse_play(code)
