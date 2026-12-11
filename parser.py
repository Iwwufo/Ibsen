import xml.etree.ElementTree as ET
import re
from collections import Counter
import json, os
os.makedirs("data", exist_ok=True)
# Help identify the tag belonged to TEI in XML
ns = { 
    "tei":"http://www.tei-c.org/ns/1.0",
    "his": "http://www.example.org/ns/HIS"
}
# The original play was written by Ibsen in Dano (Danish Norwegian) in 1879
def parse_ibsen(file_path):
    tree = ET.parse(file_path)
    root= tree.getroot()
    text= root.find("tei:text",ns)
    return text
ibsen_ver= parse_ibsen("./works/Et dukkehjem 1879.xml")

# Archer had translated Ibsen's work A doll's house in 1889
def parse_archer(file_path):
    tree= ET.parse(file_path)
    root= tree.getroot()
    text= root.find("tei:text",ns)
    return text
archer_trans= parse_archer("./works/A Doll's House-William Archer.xml")

# find how many acts in one play 
ibsen_body= ibsen_ver.find("tei:body",ns)
archer_body= archer_trans.find("tei:body", ns)
ibsen_acts= ibsen_body.findall("tei:div[@type='act']", ns)
archer_acts= archer_body.findall("tei:div[@type='act']",ns)
def parse_cast(root):
    items=[]
    for item in root.findall(".//tei:castItem", ns):
        role = item.findtext("tei:role", default="", namespaces=ns).strip(" ,.")
        description = item.findtext("tei:roleDesc", default="", namespaces=ns).strip(" ,.")
        XML_ID = "{http://www.w3.org/XML/1998/namespace}id"
        item_id = item.get(XML_ID) or item.get("sameAs", "").lstrip("#")
        items.append({"id": item_id, "role": role, "desc": description})
    return items
        
# extract the dialogues, stages directions and name tags of the characters
def extract_p(paragraph):
    if paragraph is None:
        return "",""
    parts=[paragraph.text or ""]
    stage=[] 
    for child in paragraph:
        name=child.tag.split("}")[1]
        if name in ("stage","hisStage"):
            stage.append(clean(get_text(child)))
        elif name in ("ref","pb","fw"):
            pass
        else:
            parts.append(get_text(child))
        parts.append(child.tail or "")
    text="".join(parts)
    return clean(text), " ".join(stage)
def extract_dialogue(speech):
    speeches=[]
    stages=[]
    for child in speech:
        name=child.tag.split("}")[1]
        if name == "p":
            dialogue,stage=extract_p(child)
            speeches.append(dialogue)
            stages.append(stage)
        elif name =="spOpener":
            for sub in child:
                sub_name=sub.tag.split("}")[1]
                if sub_name == "hisStage":
                    stages.append(clean(get_text(sub)))
                else:
                    pass
        elif name in ("hisStage","stage"):
            stages.append(clean(get_text(child)))
    lines="".join(speeches)
    lines=re.sub(r"\u2010\s*","",lines)
    return clean(" ".join(lines.split())),clean( " ".join(stages))
def pick_reading(app):
    for hisRdg in app:
        wit=(hisRdg.get("wit")or "")
        wit_list=wit.split()
        if "Du79" in wit_list:
            return hisRdg
    return app[0]  
def get_text(el):
    name = el.tag.split("}")[1]
    if name in ("ref","pb","fw"):
        return ""
    elif name == "app":
        chosen_app=pick_reading(el)
        return get_text(chosen_app)
    parts = [el.text or ""]
    for child in el:
        parts.append(get_text(child))
        parts.append(child.tail or "")
    return "".join(parts)
def clean(text):
    text=re.sub(r"\u2010\s*","",text)
    text = " ".join(text.split())
    return text
no_speeches=[]
no_scene_stages=[]
for act in ibsen_acts:
    act_number= act.get("n")
    speech_count=0
    for child in act:
        name=child.tag.split("}")[1]
        if name == "hisStage":
            no_scene_stages.append({"act":act_number,"after_speech":speech_count,"text":clean(get_text(child))})
        elif name =="hisSp":
            speaker_id= child.get("who")   
            dialogue,stage=extract_dialogue(child)
            no_speeches.append({"act":act_number,"idx": speech_count+1,"who":speaker_id,"text":dialogue,"stage":stage})
            speech_count+=1
en_speeches =[]
en_scene_stages=[]

for act in archer_acts:
    act_number=act.get("n")
    speech_count=0
    for child in act:
        name=child.tag.split("}")[1]
        if name == "stage":
            en_scene_stages.append({"act":act_number,"after_speech":speech_count,"text":clean(get_text(child))})
        elif name == "sp":
            speaker_id= child.get("who").lstrip("#")
            dialogue,stage = extract_dialogue(child)
            en_speeches.append({"act":act_number, "idx": speech_count+1,"who":speaker_id,"text":dialogue,"stage":stage})
            speech_count+=1 

