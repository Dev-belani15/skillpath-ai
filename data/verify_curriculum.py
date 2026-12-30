"""Verify the shipped curriculum, including independently computed numerical keys."""
from collections import Counter
from fractions import Fraction as F
from math import ceil
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True
from build_curriculum import build

duration = 14 * 60 + 40 + 95
expected = {
    "arithmetic": [28+17,62-19,7*6,36//4,-3+8,18-3*4,53%8,5*12-14,
        f"{duration//60:02d}:{duration%60:02d}",ceil(F(74,12)),(96-18)//3,4*9-8+3],
    "fractions": [F(3,10),F(2,3),F(7,8)-F(3,8),max(map(F,("5/6","3/4","2/3","1/2"))),
        F(1,3)+F(1,4),F(2,5)*35,1+F(3,4)+F(1,2),F(3,4)*F(2,3),F(5,6)//F(1,6),
        F(3,4)-F(1,3),F(1,3)*F(3,5),1-F(3,8)-F(1,2)],
    "decimals": [F(7,100),max(map(F,("0.507","0.57","0.075","0.509"))),F("1.25")+F("0.4"),
        2-F(".35"),round(F("4.286"),2),4*F("2.35"),F(".72")*1000,F("4.8")/6,F("1.2")/F(".24"),
        F(".6")*F(".7"),sum(map(F,("3.4","3.55","3.25")))/3,F("12.5")-3*F("2.75")],
    "percentages":[F(12,100)*100,F(25,100)*80,F(7,100),F(30,60)*100,240*F(15,100),
        50*(1+F(8,100)),F(18,24)*100,F(50-40,40)*100,64/F(".80"),150*F("1.1")*F(".9"),
        80-62,420/F(".35")],
    "algebra":[3*6+2,21-9,35//5,2*4+1,(17+3)//4,7-2+1,(-2)**2+3,5+5*4,27//3-2,
        next(v for v in range(50) if 12+4*v == 6*v),
        next(v for v in range(50) if sum(range(v,v+3)) == 48),31-2*9],
    "geometry":[2*(8+3),7*4,36//4,90-34,F(10*7,2),2*6,4*3*5,180-48-67,9*6-2*3,
        F(24*16,12*8),30//2-9,100*30],
}

def parsed(text):
    if ":" in text:
        hh, mm = text.split(":")
        assert len(hh)==2 and len(mm)==2 and int(hh) in range(24) and int(mm) in range(60)
        return text
    return F(text)

def verify():
    data=json.loads(Path(__file__).with_name("curriculum.json").read_text(encoding="utf-8"))
    assert data == build(), "Published JSON differs from the edited source; run build_curriculum.py"
    assert set(data) == {"skills","questions"}
    skills = data["skills"]; questions = data["questions"]
    assert [s["id"] for s in skills] == list(expected)
    seen=set()
    for s in skills:
        assert set(s)=={"id","title","description","prerequisites","lesson"}
        assert s["id"] not in seen and len(set(s["prerequisites"]))==len(s["prerequisites"])
        assert set(s["prerequisites"]) <= seen and (s["id"]=="arithmetic") == (not s["prerequisites"])
        assert all(s[key].strip() for key in ("title","description","lesson"))
        seen.add(s["id"])
    assert len({q["id"] for q in questions}) == len({q["prompt"] for q in questions}) == len(questions) == 72
    assert {q["skill_id"] for q in questions} == seen
    for sid, key in expected.items():
        rows=[q for q in questions if q["skill_id"]==sid]
        assert len(rows)==len(key)==12
        assert Counter(q["difficulty"] for q in rows) == {"foundation":4,"practice":4,"challenge":4}
        assert Counter(q["correct_choice"] for q in rows) == {0:3,1:3,2:3,3:3}
        for i,(q,answer) in enumerate(zip(rows,key),1):
            assert set(q)=={"id","skill_id","prompt","choices","correct_choice","explanation","hint","difficulty"}
            assert q["id"]==f"{sid}-{i:02d}"
            assert all(q[k].strip() for k in ("hint","prompt","explanation"))
            choices=list(map(parsed,q["choices"]))
            assert len(choices)==len(set(choices))==4, q["id"]
            assert [j for j,v in enumerate(choices) if v==answer]==[q["correct_choice"]], q["id"]
    print("PASS: 6 connected skills, 72 distinct questions, 288 unambiguous options, 72 checked answers.")

if __name__=="__main__":
    verify()
