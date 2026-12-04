"""Evidence-first Infobox extraction and bilingual, rule-based NLP baseline.
No LLM-generated facts; no co-occurrence edges; ambiguous text remains review-only.
"""
import hashlib,html,json,re,sys,unicodedata
from pathlib import Path
from wiki_client import ROOT,DATA,readjson,save
sys.path.insert(0,str(ROOT/'vendor'))
import mwparserfromhell as mw

def clean(value):
    value=re.sub(r'<ref\b[^>]*>.*?</ref>|<ref\b[^>]*/>|<!--.*?-->', '',str(value),flags=re.S|re.I)
    return ' '.join(html.unescape(mw.parse(value).strip_code()).split())

def titlekey(lang,title):
    title=unicodedata.normalize('NFC',title.replace('_',' ').strip().split('#')[0])
    return lang+':'+(title[:1].upper()+title[1:])

def linked(value):
    out=[]
    for link in mw.parse(str(value)).filter_wikilinks():
        target=clean(link.title).split('#')[0]
        if target and ':' not in target:
            out.append((target,clean(link.text if link.text is not None else link.title)))
    return list(dict.fromkeys(out))

def timebounds(raw):
    years=re.findall(r'(?<!\d)(?:18|19|20)\d{2}(?!\d)',clean(raw))
    if not years:return '',''
    short=re.fullmatch(r'\s*((?:18|19|20)\d{2})\s*[-–—]\s*(\d{2})\s*',clean(raw))
    if short:
        begin=int(short[1]);finish=(begin//100)*100+int(short[2])
        if finish<begin:finish+=100
        return str(begin),str(finish)
    # Open-ended intervals have unknown end, not an invented current year.
    return years[0],years[-1] if len(years)>1 else ('' if re.search(r'[-–—]',clean(raw)) else years[0])

def football_box(text):
    for t in mw.parse(text).filter_templates(recursive=False):
        name=clean(t.name).casefold().replace('_',' ')
        if ('infobox' in name and any(x in name for x in ('football biography','football player','cầu thủ bóng đá'))) or name.startswith('thông tin tiểu sử bóng đá'):
            return t
    return None

def fact(page,relation,target,kind,section,evidence,method,**attrs):
    a=titlekey(page['lang'],page['title']);b=titlekey(page['lang'],target)
    base=dict(source_key=a,target_key=b,target_expected_type=kind,relation=relation,
        start_time='',end_time='',time_raw='',section=section,evidence=evidence,
        source_url=f"https://{page['lang']}.wikipedia.org/w/index.php?oldid={page['revision_id']}",
        source_page_id=page['pageid'],source_revision_id=page['revision_id'],language=page['lang'],
        extraction_method=method,rule_id='',review_status='unreviewed',
        source_expected_type='Person',context='',scope='career_context',**{})
    base.update(attrs)
    base['candidate_id']='c_'+hashlib.sha256(json.dumps(base,sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:20]
    return base

def infobox_facts(page):
    box=football_box(page['wikitext'])
    if box is None:return [],[dict(page=page['title'],reason='no_supported_football_infobox')]
    params={str(p.name).strip().casefold():str(p.value).strip() for p in box.params}
    edges=[];issues=[]
    for key,value in params.items():
        m=re.fullmatch(r'(youthclubs|clubs|nationalteam|managerclubs)(\d+)',key)
        if not m:continue
        family,index=m.groups()
        yearprefix={'youthclubs':'youthyears','clubs':'years','nationalteam':'nationalyears','managerclubs':'manageryears'}[family]
        year=params.get(yearprefix+index,'');start,end=timebounds(year)
        targets=linked(value)
        if len(targets)!=1:
            issues.append(dict(page=page['title'],field=key,value=value,reason='missing_or_multiple_linked_targets'));continue
        target,label=targets[0]
        kind='NationalTeam' if family=='nationalteam' else 'Club'
        relation={'youthclubs':'YOUTH_TRAINED_AT','clubs':'PLAYED_FOR','nationalteam':'REPRESENTED_NATIONAL_TEAM','managerclubs':'HEAD_COACH_OF'}[family]
        lower=clean(value).casefold()
        if family=='clubs' and re.search(r'\bloan\b|cho mượn|→',lower):relation='LOANED_TO'
        if family=='managerclubs':
            if re.search(r'assistant|trợ lý',lower):relation='ASSISTANT_COACH_OF'
            elif re.search(r'youth coach|đào tạo trẻ|huấn luyện trẻ',lower):relation='YOUTH_COACH_OF'
            elif re.search(r'goalkeep|thủ môn|technical|director|giám đốc|fitness|thể lực',lower):
                issues.append(dict(page=page['title'],field=key,value=value,reason='specialist_role_not_head_coach'));continue
            # Club/national team subtype will be determined from the target article.
            kind='Team'
        if family=='youthclubs':kind='DevelopmentTeam'
        ev=f'| {yearprefix}{index} = {year}\n| {key} = {value}'
        edges.append(fact(page,relation,target,kind,'Infobox',ev,'infobox',
            start_time=start,end_time=end,time_raw=year,rule_id='infobox_'+family,
            context=key))
    return edges,issues

def career_sections(text):
    """Keep career prose, skip tables, honours, personal life, citations and statistics."""
    chunks=re.split(r'(?m)^(={2,6})\s*(.*?)\s*\1\s*$',text)
    active=False;hierarchy=[]
    for i in range(1,len(chunks),3):
        depth=len(chunks[i]);heading=clean(chunks[i+1]);body=chunks[i+2]
        while hierarchy and hierarchy[-1][0]>=depth:hierarchy.pop()
        hierarchy.append((depth,heading))
        path=' / '.join(h for _,h in hierarchy)
        positive=re.search(r'career|sự nghiệp|huấn luyện|đội tuyển|quốc tế',path,re.I)
        negative=re.search(r'statistics|honours|personal|scandal|thống kê|danh hiệu|đời tư|bê bối',path,re.I)
        if positive and not negative:
            body=re.sub(r'\{\|.*?\|\}', '',body,flags=re.S)
            yield path,body

def sentences(body):
    body=re.sub(r'<ref\b[^>]*>.*?</ref>|<ref\b[^>]*/>|<!--.*?-->', '',body,flags=re.S|re.I)
    parsed=mw.parse(body)
    for template in list(parsed.filter_templates(recursive=False)):
        try:parsed.remove(template)
        except ValueError:pass
    body=str(parsed)
    for paragraph in body.split('\n'):
        if not paragraph.strip() or paragraph.lstrip().startswith(('*','|','!','{')):continue
        paragraph=re.sub(r'<ref\b[^>]*>.*?</ref>|<ref\b[^>]*/>|<!--.*?-->', '',paragraph,flags=re.S|re.I)
        # Hide wikilinks before sentence segmentation (periods occur in club titles).
        mentions={}
        def hide(m):
            value=m.group(1);target,_,label=value.partition('|')
            token=f'ENTITY{len(mentions)}TOKEN'
            mentions[token]=(target.split('#')[0].strip(),clean(label or target))
            return token
        marked=re.sub(r'\[\[([^\]]+)\]\]',hide,paragraph)
        marked=clean(marked)
        marked=re.sub(r'\b(F\.C\.|F\. C\.|Dr\.|Mr\.)',lambda m:m[0].replace('.','∯'),marked)
        for sentence in re.split(r'(?<=[.!?])\s+(?=[A-ZÀ-Ỹ0-9])',marked):
            sentence=sentence.replace('∯','.')
            evidence=sentence
            for token,(target,label) in mentions.items():evidence=evidence.replace(token,label)
            yield sentence,evidence,{k:v for k,v in mentions.items() if k in sentence}

NEGATIVE=re.compile(r'\b(?:not|never|denied|rumou?rs?|reportedly|could|might|would|trial|trials|offered|linked with)\b|không|tin đồn|thử việc|dự kiến|có thể|được cho là',re.I)

def subject_present(prefix,page):
    # Pronoun resolution is intentionally tentative; every NLP result requires review.
    name=re.sub(r'\s*\([^)]*\)','',page['title']).strip()
    prefix=re.sub(r'ENTITY\d+TOKEN','',prefix).strip()
    return bool(re.search(r'\b(?:he|his|ông|anh|cậu)\b',prefix,re.I) or name.casefold() in prefix.casefold()
        or (len(name.split())>1 and ' '.join(name.split()[-2:]).casefold() in prefix.casefold()))

def nlp_facts(page):
    edges=[];blocked=[]
    movement=[('LOANED_TO',r'(?:was |is |được )?(?:loaned to|sent on loan to|cho .*?mượn (?:tại |đến )?)'),
        ('TRANSFERRED_TO',r'(?:transferred to|chuyển (?:đến|sang))'),
        ('RETURNED_TO',r'(?:returned to|trở lại)'),
        ('JOINED_CLUB',r'(?:joined|signed for|gia nhập)')]
    passive=[('CALLED_UP_PLAYER',r'(?:called[ -]up|triệu tập)'),
        ('PROMOTED_PLAYER',r'(?:promoted|đôn|đưa)[^.]{0,65}?(?:first[ -]team|senior team|đội (?:một|1))'),
        ('DISCOVERED_PLAYER',r'(?:discovered|spotted|phát hiện)'),
        ('TRAINED_PLAYER',r'(?:trained|coached|đào tạo|huấn luyện)')]
    for section,body in career_sections(page['wikitext']):
        for marked,evidence,mentions in sentences(body):
            if not mentions:continue
            if NEGATIVE.search(evidence):
                blocked.append(dict(page=page['title'],section=section,evidence=evidence,reason='negation_uncertainty_or_trial'));continue
            years=re.findall(r'\b(?:19|20)\d{2}\b',evidence)
            start=years[0] if len(set(years))==1 else ''
            for relation,trigger in movement:
                if re.search(r'managerial|coaching|huấn luyện',section,re.I):continue
                if re.search(r'as (?:a |the )?(?:head )?(?:coach|manager)|làm (?:HLV|huấn luyện viên)',evidence,re.I):continue
                pattern=r'(?P<prefix>.*?)\b'+trigger+r'\s+(?:(?:the|a|an|club|side|team|CLB|câu lạc bộ|đội bóng)\s+){0,4}(?P<target>ENTITY\d+TOKEN)'
                m=re.search(pattern,marked,re.I)
                if not m or not subject_present(m['prefix'],page):continue
                target,label=mentions[m['target']]
                if ':' in target:continue
                edges.append(fact(page,relation,target,'Club',section,evidence,'nlp_rule',
                    rule_id='movement_'+relation.lower(),start_time=start,
                    context='Page-subject/pronoun attribution; manual review required.'))
                break
            for relation,trigger in passive:
                if relation=='CALLED_UP_PLAYER' and not re.search(r'international|national|quốc tế|quốc gia|đội tuyển|Vietnam|Việt Nam|U[ -]?\d{2}',section+' '+evidence,re.I):continue
                pattern=r'(?P<prefix>.*?)'+trigger+r'[^.!?]{0,100}?(?:\bby\b|bởi)\s+(?:(?:the|then|head|coach|manager|HLV|huấn luyện viên)\s+){0,5}(?P<coach>ENTITY\d+TOKEN)'
                m=re.search(pattern,marked,re.I)
                if not m or not subject_present(m['prefix'],page):continue
                coach,_=mentions[m['coach']]
                if ':' in coach:continue
                e=fact(page,relation,page['title'],'Person',section,evidence,'nlp_rule',
                    source_key=titlekey(page['lang'],coach),rule_id='passive_'+relation.lower(),start_time=start,
                    context='Explicit by/bởi agent; team context needs review.')
                edges.append(e)
            # Active coach -> player, only when the grammatical subject matches this page.
            for relation,trigger in [('CALLED_UP_PLAYER',r'called[ -]up|triệu tập'),
                                     ('PROMOTED_PLAYER',r'promoted|đôn'),
                                     ('DISCOVERED_PLAYER',r'discovered|spotted|phát hiện'),
                                     ('TRAINED_PLAYER',r'trained|coached|đào tạo')]:
                if relation=='CALLED_UP_PLAYER' and not re.search(r'international|national|quốc tế|quốc gia|đội tuyển|Vietnam|Việt Nam|U[ -]?\d{2}',section+' '+evidence,re.I):continue
                m=re.search(r'(?P<prefix>.*?)(?:'+trigger+r')\s+(?P<player>ENTITY\d+TOKEN)',marked,re.I)
                if not m or not subject_present(m['prefix'],page):continue
                if re.search(r'was|được',m['prefix'],re.I):continue
                if relation=='PROMOTED_PLAYER' and not re.search(r'first[ -]team|senior team|đội một|đội 1',marked,re.I):continue
                target,_=mentions[m['player']]
                if ':' not in target:
                    edges.append(fact(page,relation,target,'Person',section,evidence,'nlp_rule',
                        start_time=start,rule_id='active_'+relation.lower(),context='Active subject attributed to page; manual review required.'))
    return edges,blocked

def main():
    seeds=readjson(DATA/'seeds.json',{}); aliases=readjson(DATA/'aliases.json',{})
    seedkeys=set(seeds)
    for k in list(seedkeys):
        if k in aliases:seedkeys.add(aliases[k])
    facts=[];issues=[];processed=[]
    for path in sorted((DATA/'pages').glob('*.json')):
        page=readjson(path)
        if titlekey(page['lang'],page['title']) not in seedkeys or page['disambiguation']:continue
        a,b=infobox_facts(page);c,d=nlp_facts(page)
        facts.extend(a+c);issues.extend(b+d)
        processed.append(dict(lang=page['lang'],title=page['title'],infobox=len(a),nlp=len(c),revision=page['revision_id']))
        if len(processed)%100==0:print(f'Extracted {len(processed)} pages, {len(facts)} candidates',flush=True)
    unique={f['candidate_id']:f for f in facts}
    save(DATA/'candidates.json',list(unique.values()));save(DATA/'extraction_issues.json',issues)
    save(DATA/'extraction_manifest.json',processed)
    print(f'Extraction: {len(processed)} pages; {len(unique)} candidate statements',flush=True)

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8');main()
