import io, json, sys
T = r"C:\dev\tmp"
# slot -> (char, conf) best per slot from OCR tables
slot_best = {}
for f in ("slot_ocr3.tsv", "slot_ocr2.tsv", "slot_ocr.tsv"):
    for line in io.open(T + "\\" + f, encoding="utf-8").read().splitlines():
        s, t, c = line.split("\t")
        s = int(s); c = float(c)
        if len(t) != 1:
            continue
        if s not in slot_best or c > slot_best[s][1]:
            slot_best[s] = (t, c)
print("single-char slots:", len(slot_best))

char2slot = {}
slot2char = {}
for s, (ch, conf) in sorted(slot_best.items(), key=lambda kv: -kv[1][1]):
    if ch in char2slot or s in slot2char:
        continue
    char2slot[ch] = [s, conf]
    slot2char[s] = ch
print("unique char->slot:", len(char2slot))

# variant-resolved additions (only if both sides free)
var = json.load(io.open(T + r"\variant_resolved.json", encoding="utf-8"))
added = 0
for ch, s in var.items():
    s = int(s)
    if ch in char2slot or s in slot2char:
        continue
    char2slot[ch] = [s, 1.0]
    slot2char[s] = ch
    added += 1
print("variant added:", added)

# manual finds
for ch, s in {"戲": 1487}.items():
    if ch not in char2slot and s not in slot2char:
        char2slot[ch] = [s, 1.0]
        slot2char[s] = ch
        print("manual added", ch, s)
    else:
        print("manual conflict", ch, s, "existing char:", char2slot.get(ch), "slot char:", slot2char.get(s))

json.dump(char2slot, io.open(T + r"\ocr_slot_map3.json", "w", encoding="utf-8"), ensure_ascii=False)
print("wrote ocr_slot_map3.json", len(char2slot))
# report key chars
for ch in "要開開始教學確定遊戲說明真蘿":
    print(ch, char2slot.get(ch))
