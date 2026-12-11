"""Unit regression tests for classify_at v2 (golden cases G1-G6 + guards)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'extractor.py'), encoding='utf-8').read().split("if __name__ == '__main__':")[0]
ns = {'__file__': os.path.join(HERE, 'extractor.py')}; exec(src, ns)
cl = ns['classify_at']; cl1 = ns['classify_at_v1']

CASES = [
    # name, sentence, ref_start_token, selfkey, ctx, expected ('SELF' = selfkey)
    ('G1 bare Kodekso self-ref', 'nurodyto Kodekso 29-2 straipsnio 7 dalyje nustatyta tvarka', '29-2', 'code_IX-2152', {'self_is_code': True}, 'SELF'),
    ('G2 unknown-law list', 'taikant Lietuvos Respublikos elektroninių ryšių įstatymo 85 straipsnio 2 ir 3 dalių, 86, 88, 89, 92, 93 ir 94 straipsnių nuostatas', '86', 'code_IX-2152', {'self_is_code': True}, 'OTHERLAW'),
    ('G3 named law second ref', 'asmenys, nurodyti Valstybinio socialinio draudimo įstatymo 4 straipsnio 1-4 dalyse ir 6 straipsnio 4 dalyje', '6', 'rand_IX-110', {}, 'OTHERLAW'),
    ('G5 EU treaty art 140', 'pagal Sutarties dėl Europos Sąjungos veikimo 140 straipsnio 3 dalį nustatytas kursas', '140', 'rand_XII-828', {}, 'EU'),
    ('G6 named law no quote', 'sąlygas nustato Žemės paėmimo visuomenės poreikiams įgyvendinant ypatingos valstybinės svarbos projektus įstatymo 6 straipsnio 6 dalies nuostatos', '6', 'rand_XIV-3051', {}, 'OTHERLAW'),
    ('guard SELF šio įstatymo', 'šio įstatymo 11 straipsnio 5 dalyje numatytas mokestis', '11', 'rand_IX-1565', {}, 'SELF'),
    ('guard sample CK', 'pagal Civilinio kodekso 4.82 straipsnio 3 dalies nuostatas', '4.82', 'rand_IX-1565', {}, 'CK'),
    ('guard sample BK in CK', 'pagal Baudžiamojo kodekso 90 straipsnį', '90', 'CK', {}, 'BK'),
    ('amending bare -> TARGET', 'Pakeisti 30 straipsnio 1 dalies 6 punktą', '30', 'rand_X', {'amending_target': 'T'}, 'TARGET'),
    ('non-amending bare -> self', 'taikoma 30 straipsnio 1 dalis', '30', 'rand_X', {}, 'SELF'),
    ('amending quoted šio -> TARGET', 'Pakeisti 6 straipsnį ir jį išdėstyti taip: „6) pagal šio įstatymo 11 straipsnio nuostatas“', '11', 'rand_X', {'amending_target': 'T'}, 'TARGET'),
    ('amending quoted bare -> TARGET', 'Pakeisti 31 straipsnio 2 dalį ir ją išdėstyti taip: „2) šio įstatymo 31 straipsnio 2 dalyje nurodytus veiksmus“', '31', 'rand_X', {'amending_target': 'T'}, 'TARGET'),
    ('amending quoted šio across sentences', 'Pakeisti 125-2 straipsnį ir jį išdėstyti taip: „2 straipsnis. PVM kompensavimas 1. Iš biudžeto kompensuojamas už šio Įstatymo 19 straipsnio 3 dalies prekes“', '19', 'rand_X', {'amending_target': 'T'}, 'TARGET'),
    ('amending point after quoted block', '„4. Europos priežiūros institucijos.“ 3. Pakeisti 4 straipsnio 16 dalį ir ją išdėstyti taip: „16. Šio straipsnio 1 dalyje“', '4', 'rand_X', {'amending_target': 'T'}, 'TARGET'),
    ('guard KONST', 'pagal Konstitucijos 148 straipsnį', '148', 'BK', {}, 'KONST'),
    ('guard EU regulation', 'pagal Reglamento (EB) Nr. 883/2004 5 straipsnį', '5', 'BK', {}, 'EU'),
    ('guard CPK not stolen by generic', 'Civilinio proceso kodekso 3 straipsnis', '3', 'CK', {}, 'CPK'),
    ('pair under named law', 'nutrauktos Krašto apsaugos sistemos organizavimo ir karo tarnybos įstatymo 37 ir 38 straipsniuose numatytais pagrindais', '37', 'rand_VIII-724', {}, 'OTHERLAW'),
    ('BPK308 multi-comma list', 'pagal BPK 258 straipsnio 2 dalį ir Bausmių vykdymo kodekso 67, 68, 69 straipsniuose numatytą tvarką', '67', 'BPK', {}, 'OTHERLAW'),
    ('G9 skyriaus intervening', 'skundą dėl Lietuvos Respublikos elektroninių ryšių įstatymo IX skyriaus, išskyrus 73 straipsnio 5 dalį, 76 straipsnio 7 dalį', '73', 'rand_I-1374', {}, 'OTHERLAW'),
    ('bare Įstatymo base -> self', 'išmokamos Įstatymo 4 straipsnio 4 dalies 1 punkte nurodytos sumos', '4', 'rand_X', {}, 'SELF'),
    ('bare Įstatymo amending quote -> TARGET', 'Pakeisti 53 straipsnio 3 dalį ir ją išdėstyti taip: „2. Įstatymo 2 straipsnio 18 dalies nuostatos įsigalioja“', '2', 'rand_X', {'amending_target': 'T'}, 'TARGET'),
]

def test_identifiers():
    _rp = os.path.join(HERE, 'resolver.py')
    rsrc = open(_rp, encoding='utf-8').read().rsplit("\nif __name__", 1)[0]
    rns = {'__file__': _rp}; exec(rsrc, rns)
    dok, q, phrase = rns['identifiers']('kreiptis pagal Asmens duomenų, tvarkomų teisėsaugos ar nacionalinio saugumo tikslais, įstatymo')
    ok = phrase is not None and 'Asmens' in phrase and 'tvarkomų' in phrase and 'tikslais' in phrase
    print(f"{'PASS' if ok else 'FAIL'} G10 comma title phrase: {phrase!r}")
    return 0 if ok else 1

def main():
    fails = 0
    for name, s, ref, selfkey, ctx, expect in CASES:
        pos = s.index(ref)
        got = cl(s, pos, selfkey, ctx)
        exp = selfkey if expect == 'SELF' else expect
        v1 = cl1(s, pos, selfkey)
        ok = got == exp
        if not ok: fails += 1
        print(f"{'PASS' if ok else 'FAIL'} {name}: v2={got} expect={exp} (v1={v1})")
    print(f"\n{len(CASES)-fails}/{len(CASES)} classifier cases passed")
    f2 = test_identifiers()
    return 1 if (fails or f2) else 0

if __name__ == '__main__':
    sys.exit(main())
