import json, os, collections, re
from pathlib import Path
root=Path(r"E:\try-ai\Clockmaker_Blender")
amap=root/"01_asset_map"
alias=json.loads((amap/"report_aliases.json").read_text(encoding="utf-8"))
shared=json.loads((amap/"report_shared_textures.json").read_text(encoding="utf-8"))
def key(e): return (e.get("Source"),e.get("PathID"),e.get("Type"),e.get("Name"))
entries={key(e):e for e in alias["entries"]}
for e in shared["entries"]: entries[key(e)]=e
watch={k:e for k,e in entries.items() if "watchmaker" in (e.get("Name") or "").lower() or "watchmaker" in (e.get("Container") or "").lower()}
shared_names={"M_180_Male_FaceMap_01","M_180_Male_Face_ExpressionMap_00","Matcap_34","MaterialIDValuesLUTPhainon_00_Mat_Body_D"}
for k,e in entries.items():
    if e.get("Name") in shared_names and e.get("Type")=="Texture2D": watch[k]=e
# core character entries in avatar_00 container, main materials/textures/meshes/deformation
core=[e for e in watch.values() if "/avatar/watchmaker/avatar_00/" in (e.get("Container") or "").lower()]
by_type=collections.Counter(e["Type"] for e in watch.values())
by_source=collections.Counter(os.path.basename(e["Source"]) for e in watch.values())
print("watchmaker+shared entries",len(watch),"core avatar_00",len(core)); print("by type",dict(by_type)); print("sources",by_source.most_common(12))
print("animators:",[e["Name"] for e in watch.values() if e["Type"]=="Animator"])
print("textures:",sorted({e["Name"] for e in watch.values() if e["Type"]=="Texture2D"}))
print("materials:",sorted({e["Name"] for e in watch.values() if e["Type"]=="Material"}))
# core asset dependency subset we actually used
used_names={"Avatar_Watchmaker_00_Model_Chara","Body","Face","Hair","Face_Mask","Watchmaker_00_Mat_Body_S","Watchmaker_00_Mat_Face","Watchmaker_00_Mat_Hair","Watchmaker_00_Mat_EyeSpecular","Avatar_Watchmaker_00_Body_Color_A_L","Avatar_Watchmaker_00_Body_LightMap_L","Avatar_Watchmaker_00_Face_Color","Avatar_Watchmaker_00_Hair_Color","Avatar_Watchmaker_00_Mat_EyeSpecular","M_180_Male_FaceMap_01","M_180_Male_Face_ExpressionMap_00","Matcap_34","MaterialIDValuesLUTPhainon_00_Mat_Body_D","Avatar_Watchmaker_00_Body_Mask_L","Avatar_Watchmaker_00_Body_Cool_Ramp","Avatar_Watchmaker_00_Body_Warm_Ramp","Avatar_Watchmaker_00_Hair_LightMap","Avatar_Watchmaker_00_Hair_Cool_Ramp","Avatar_Watchmaker_00_Hair_Warm_Ramp"}
used=[e for e in watch.values() if e["Name"] in used_names]
print("used names entries",len(used), collections.Counter(e["Type"] for e in used))
used_set={e["Name"] for e in used}
print("missing used names",used_names-used_set)
report={
 "identity":{
  "display_name_zh":"钟表匠 / 失乡客（Hearthlorn）",
  "display_name_en":"The Watchmaker / Hearthlorn (adult Mikhail Char Legwork)",
  "internal_character_name":"Watchmaker_00",
  "internal_character_animator":"Avatar_Watchmaker_00_Model_Chara",
  "game_build_found":"SR 4.8 (StreamingAssets\\Asb\\Windows)",
  "note":"本机4.8资产表里没有名为 Hearthlorn 的条目；成人钟表匠的美术资产实际以 Watchmaker_00 命名。README中有身份与外观核对。"
 },
 "source_asset_map":{"file":"01_asset_map/assets_map.json","game_type":"SR","asset_entries_total":8126020,"bytes":3748033869},
 "search":{"patterns_tested":["Hearthlorn","Hearth_lorn","Misha","Mikhail","Watchmaker","Clockmaker"],"hearthlorn_entries":0,"misha_and_watchmaker_report":"01_asset_map/report_aliases.json","target_filter":"Name/Container 含 watchmaker，或为核心材质直接引用的共用贴图"},
 "summary":{"entries":len(watch),"by_type":dict(sorted(by_type.items())),"by_source_block":dict(sorted(by_source.items()))},
 "core_character_files_used_for_blend":[e for e in used],
 "all_watchmaker_related_entries":sorted(watch.values(),key=lambda e:(e["Type"],e["Name"],e["PathID"],e["Source"])),
}
out=amap/"钟表匠_相关资产.json"
out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print("wrote",out,out.stat().st_size)
