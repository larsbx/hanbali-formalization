"""Q127-only digital witness replay. Output metadata, never the provider's text."""
import hashlib
import json
import re
import sys

from check_research_tracks import require
from plan_alpha import canonical

WORK = "ibn_rajab.taqrir_qawaid"
WITNESS = "openiti-rajab-shamela21730"
PROVIDER = "7b745ec7b83d6d4971f937364dbdec2fe0ba2a40"
URL = "https://raw.githubusercontent.com/OpenITI/0800AH/7b745ec7b83d6d4971f937364dbdec2fe0ba2a40/data/0795IbnRajabHanbali/0795IbnRajabHanbali.Qawacid/0795IbnRajabHanbali.Qawacid.Shamela0021730-ara1.completed"
EDITION = "Dār al-Fikr (Shamela 21730), OpenITI .completed"
SOURCE = "f077fdf1ba4ec9cfecafed8b5e0023e850f57084e17463847cc238e3d1128e68"
OBJECT = "448dee395cb80611b189dcc0b9f866c4d6bc254f"
PINS = {
    "corpus/registry.json": "3fbc26479d52d7c7b3663fbd0e03e0db1201c767",
    "corpus/lock.json": "c0d8b4bc66303d2523c00e46df217284683023a7",
    "corpus/records/openiti-rajab-shamela21730.jsonl": "b599ebdb37efc8383295c189569188b6026b33ef",
    "pipeline/usul_corpus/__init__.py": "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    "pipeline/usul_corpus/arabic.py": "eae1a6a3a584d1ddcfd51fc0b209721091916bec",
    "pipeline/usul_corpus/hudud.py": "a926a6753ee9acdc1d6c27e75f08e282df8d4c45",
    "pipeline/usul_corpus/openiti.py": "872287173db48f33701bd7fceada58f019bff9bb",
    "pipeline/usul_corpus/records.py": "06ff9d801ed577ec01121e12e7ef96bf7d4cb4f2",
    "pipeline/usul_corpus/segment.py": "69bdfb6d08db829dabf5b8e2d89d3adc195bb5bb",
}
LIMITS = [
    "One locked OpenITI transcription, Q127 only. No edition authentication or manuscript collation.",
    "UTF-8 ranges bound excerpts, not full cases. Bounds can include markup and overlap.",
    "Candidate segmentation and readings unreviewed. No IDA admission, SourceRef or authority.",
]


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def identity(registry, lock, metadata, raw):
    works = [w for w in registry["works"] if w["id"] == WORK]
    owners = [(w["id"], v) for w in registry["works"] for v in w.get("witnesses", [])
              if v["id"] == WITNESS]
    require(len(works) == len(owners) == 1 and owners[0][0] == WORK, "Ambiguous witness")
    work, v = works[0], owners[0][1]
    require(work["rights"] == "public_domain_text" and v["kind"] == "openiti"
            and v["edition"] == EDITION and v["commit"] == PROVIDER
            and f"https://raw.githubusercontent.com/OpenITI/{v['repo']}/{PROVIDER}/{v['path']}" == URL,
            "Edition mismatch")
    spec = dict(witness=WITNESS, url=URL, bytes=1660710, sha256=SOURCE)
    require(lock["witnesses"][WITNESS] == spec and metadata == dict(spec, commit=PROVIDER),
            "Registry, lock and worklist disagree")
    require(len(raw) == spec["bytes"] and sha(raw) == SOURCE and blob(raw) == OBJECT,
            "Wrong witness bytes")
    return work


def compact(text):
    return "".join(text.split())


def offsets(raw, section):
    # Independent byte cursor over physical lines. Cross-check its projection
    # against the upstream parser before locating any record.
    headers = list(re.finditer(rb"(?m)^###[ \t]*\|", raw))
    lo, hi = (headers[i].start() for i in (128, 129))
    require((lo, hi) == (1083224, 1097210) and sha(raw[lo:hi]) ==
            "a471523ba17754c35257e0873798633487f6a1221aa3615f43fd64d1a4bb176d",
            "Q127 section drift")
    cursor = raw.index(b"\n", lo) + 1
    chars, spans = [], []
    for line in raw[cursor:hi].splitlines(keepends=True):
        for match in re.finditer(r"^~~|^#|PageV\d+P\d+|.", line.decode()):
            token = match.group()
            stop = cursor + len(token.encode())
            if len(token) == 1 and not token.isspace() and not (match.start() == 0 and token == "#"):
                chars.append(token)
                spans.append((cursor, stop))
            cursor = stop
        if line.endswith(b"\n"):
            cursor += 1
    require(cursor == hi and "".join(chars) == compact(section), "Projection mismatch")
    return "".join(chars), spans, (lo, hi)


def bind(raw, section, generated, lines, extracted):
    text, spans, bounds = offsets(raw, section)
    require(len(generated) == len(lines) == len(extracted) == 10, "Record count")
    ranges = []
    for i, (row, line, item) in enumerate(zip(generated, lines, extracted)):
        require(canonical(row) == canonical(json.loads(line)) and row["id"] == item["id"]
                and row["locator"] == item["locator"] and sha(line) == item["lineSha256"],
                "Candidate record mismatch")
        excerpt = row["case_ar" if i else "excerpt_ar"]
        needle = compact(excerpt)
        index = text.find(needle)
        require(needle and index >= 0 and index == text.rfind(needle), "Ambiguous excerpt")
        start, end = spans[index][0], spans[index + len(needle) - 1][1]
        require(bounds[0] <= start < end <= bounds[1], "Outside Q127")
        ranges.append(dict(id=row["id"], locator=row["locator"], lineSha256=sha(line),
                           startByte=start, endByteExclusive=end, rawSha256=sha(raw[start:end]),
                           excerptSha256=sha(excerpt.encode()), compactSha256=sha(needle.encode())))
    return ranges


def replay(root, raw, result):
    data = {p: (root / p).read_bytes() for p in PINS}
    for p, pin in PINS.items():
        require(blob(data[p]) == pin, "Wrong upstream object: " + p)
    work = identity(json.loads(data["corpus/registry.json"]), json.loads(data["corpus/lock.json"]),
                    result["witnessMetadata"], raw)
    sys.path.insert(0, str(root.resolve() / "pipeline"))
    try:
        from usul_corpus import openiti, segment, records
    finally:
        sys.path.pop(0)
    for module in (openiti, segment, records):
        require(module.__file__ == str(root.resolve() / "pipeline/usul_corpus" /
                                       (module.__name__.split(".")[-1] + ".py")), "Foreign parser")
    sections = openiti.parse_markdown(raw.decode())
    units = segment.segment_headed(sections, work["segmenter"]["marker"])
    matches = [u for u in units if u.number == 127]
    require(len(matches) == 1 and matches[0].page == sections[128].page == (1, 284),
            "Q127 identity")
    rows = records.qaida_records(work, WITNESS, work["segmenter"]["kind"], "q127", matches[0])
    parent = result["parent"]["id"]
    lines = [line for line in data[f"corpus/records/{WITNESS}.jsonl"].splitlines()
             if (key := json.loads(line)["id"]) == parent or key.startswith(parent + ".")]
    ranges = bind(raw, sections[128].text, rows, lines, [result["parent"], *result["rows"]])
    return dict(provider=result["witnessMetadata"], edition=EDITION, work=WORK, gitBlob=OBJECT,
                inputBlobs=PINS, ranges=ranges, correspondence="unreviewed", releaseAuthorized=False)
