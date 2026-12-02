"""Gem Miner beta 6: the midweek meeting weeks (Life and Ministry Meeting Workbook) for the "This week's meeting" button.

Reads wol.jw.org's meeting pages and keeps, for each week: the dates, the Bible reading, the Treasures talk
theme and its verses, the Living as Christians part titles, the three song numbers and the jw.org videos the
workbook links to (titles, IDs and lengths only: no article text, no pictures). Writes gemminer/meetings.json.

Run it again every month or two (wol.jw.org has the workbook about two months ahead):
    python gemminer/make-meetings.py
"""
import datetime, html, json, os, re, sys, urllib.request

WOL = 'https://wol.jw.org'
API = 'https://b.jw-cdn.org/apis/mediator/v1/media-items/E/'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'meetings.json')
MEDIA = 'https://b.jw-cdn.org/apis/pub-media/GETPUBMEDIALINKS'
WEEKS_BACK, WEEKS_AHEAD = 1, 20


def clean_title(s):   # 'Why We "Keep Bearing Much Fruit" (July 16-22)' -> 'Why We “Keep Bearing Much Fruit”'
    s = re.sub(r'\s*\([A-Z][a-z]+ \d+[-–]\d+\)$', '', s.strip())        # the Watchtower study week
    s = re.sub(r'\s*\([A-Z][a-z]+ \d+[-–][A-Z][a-z]+ \d+\)$', '', s)
    s = re.sub(r'"(.*?)"', '“\\1”', s)
    return s


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (GemMiner meeting list)'})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read().decode('utf-8')


def text(s):
    s = re.sub(r'<[^>]+>', '', s)
    return re.sub(r'\s+', ' ', html.unescape(s).replace('​', '')).strip()


def title_case(s):   # "EZEKIEL 1-2" -> "Ezekiel 1-2", "1 SAMUEL 3" -> "1 Samuel 3"
    return re.sub(r'[A-Za-z]+', lambda m: m.group(0).capitalize() if m.group(0).lower() not in ('of',) else 'of', s)


def week(year, wk):
    page = get(f'{WOL}/en/wol/meetings/r1/lp-e/{year}/{wk}')
    m = re.search(r'href="/en/wol/d/r1/lp-e/(\d+)"', page)     # the first one is the workbook week
    if not m:
        return None
    doc = m.group(1)
    t = get(f'{WOL}/en/wol/d/r1/lp-e/{doc}')
    h1 = re.search(r'<h1[^>]*>(.*?)</h1>', t, re.S)
    heads = [(m.start(), m.group(1), text(m.group(2))) for m in re.finditer(r'<h([23])[^>]*>(.*?)</h\1>', t, re.S)]
    if not h1 or not heads:
        return None
    reading = title_case(heads[0][2])
    if not re.search(r'\d', reading):      # not a workbook week (an assembly or Memorial week page)
        return None
    songs = [int(n) for _, _, h in heads for n in re.findall(r'Song (\d+)', h)]
    parts = [(pos, h) for pos, lvl, h in heads if re.match(r'\d+\. ', h)]
    theme = re.sub(r'^\d+\. ', '', parts[0][1]) if parts else ''
    # the Treasures talk's verses: the scripture links between part 1 and part 2
    refs = []
    if len(parts) > 1:
        seg = t[parts[0][0]:parts[1][0]]
        last = ''
        for a in re.findall(r'<a [^>]*class="b"[^>]*>(.*?)</a>', seg, re.S):
            r = text(a).strip(' ,;')
            if re.match(r'^\d+(-\d+)?$', r) and last:          # "26-28" goes with "Eze 1:20,"
                r = last + ':' + r
            if re.match(r'^[1-3]?\s?[A-Za-z]+\.? \d+', r):
                refs.append(r)
                last = r.split(':')[0]
    # Living as Christians: the parts after that heading (not the Congregation Bible Study, not Local Needs)
    lac_at = next((pos for pos, _, h in heads if h.upper().startswith('LIVING AS CHRISTIANS')), None)
    lac = [re.sub(r'^\d+\. ', '', h) for pos, h in parts if lac_at and pos > lac_at]
    lac = [p for p in lac if not re.match(r'(Congregation Bible Study|Local Needs)', p)]
    # the jw.org videos the workbook points to
    # A workbook's own videos (pub-mwbv_…) come out on jw.org with the workbook issue, often after wol has the text:
    # those are kept with length 0 and the title from the workbook, and Gem Miner asks jw.org again when the week opens.
    vids = []
    for lank in dict.fromkeys(re.findall(r'finder\?lank=([A-Za-z0-9_-]+)', t)):
        try:
            m = json.loads(get(API + lank + '?clientType=www'))['media'][0]
            vids.append([m['languageAgnosticNaturalKey'], m['title'].strip(), round(m.get('duration') or 0)])
        except Exception:
            at = t.find('lank=' + lank)
            par_end = t.find('</p>', at)
            em = re.search(r'</a>\s*(?:<[^>]+>\s*)*?<em>(.*?)</em>', t[at:par_end], re.S)
            part = [h for pos, h in parts if pos < at]
            title = text(em.group(1)).rstrip('.') if em else (re.sub(r'^\d+\. ', '', part[-1]) if part else 'Workbook video')
            title = re.sub(r'^(VIDEO|DRAMATIZATION)\s+', '', title)
            vids.append([lank, title, 0])
            print('  (video', lank, 'not out yet:', title, ')', file=sys.stderr)
    # beta 6 (Mike): the publications the week refers to (Pure Worship, Watchtower, lmd/th lessons, the Bible Study
    # chapter…). Each wol citation leads to the referenced document; jw.org's own narration of it (by document number)
    # becomes a 🎧 gem. Kept: document number, jw.org's title from its recording, the publication's name, the length.
    pubs, seen = [], set()
    for href, cite in re.findall(r'<a [^>]*href="(/en/wol/pc/[^"]*)"[^>]*>(.*?)</a>', t, re.S):
        cite = text(cite)
        if cite.startswith('Song'):
            continue
        try:
            d = re.search(r'docId-(\d+)', get(WOL + href)).group(1)
        except Exception:
            continue
        if d in seen:
            continue
        seen.add(d)
        try:
            j = json.loads(get(f'{MEDIA}?docid={d}&output=json&fileformat=MP3&alllangs=0&langwritten=E&txtCMSLang=E'))
            f = j['files']['E']['MP3'][0]
            pubs.append([d, clean_title(f['title']), j.get('pubName', '').strip(), round(f.get('duration') or 0), cite])
        except Exception:
            print('  (reference', cite, d, 'has no jw.org recording)', file=sys.stderr)
    monday = datetime.date.fromisocalendar(year, wk, 1)
    return {'w': f'{year}-{wk:02d}', 'from': monday.isoformat(), 'dates': title_case(text(h1.group(1))),
            'reading': reading, 'theme': theme, 'refs': refs, 'lac': lac, 'songs': songs, 'vids': vids, 'pubs': pubs, 'doc': doc}


def main():
    today = datetime.date.today()
    weeks, misses = [], 0
    for i in range(-WEEKS_BACK, WEEKS_AHEAD + 1):
        y, w, _ = (today + datetime.timedelta(weeks=i)).isocalendar()
        try:
            wk = week(y, w)
        except Exception as e:
            print(f'{y}-{w:02d}: could not read ({e})', file=sys.stderr)
            wk = None
        if not wk:
            print(f'{y}-{w:02d}: no workbook yet')
            misses += 1
            if i > 0 and misses >= 3:        # one missing week can be an assembly; three means wol has no more yet
                break
            continue
        misses = 0
        weeks.append(wk)
        print(wk['w'], wk['dates'], '|', wk['reading'], '|', wk['theme'], '|', len(wk['vids']), 'videos,', len(wk['pubs']), 'narrated references')
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump({'made': today.isoformat(), 'weeks': weeks}, f, ensure_ascii=False, indent=0)
    print('wrote', OUT, len(weeks), 'weeks')


if __name__ == '__main__':
    main()
