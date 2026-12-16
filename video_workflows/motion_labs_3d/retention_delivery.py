"""Prepare publishing pages and replace the four reviewed Motion LAB masters."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
from urllib.parse import quote, unquote

from markdown_it import MarkdownIt


CHANNEL = Path('C:/clipping/The motion lab')
STAGE = Path(__file__).resolve().parents[2]/'renders/previews/motion-lab-retention-revisions'
LEDGER = 'YouTube Publishing.md'
HTML = 'publishing.html'
SPECS = (
    ('dry-barrel-hydrant', 'Why This Fire Hydrant Opens a Valve When You Shut It Off',
     'why-this-fire-hydrant-opens-a-valve-when-you-shut-it-off',
     'The watch cue follows the dropping water level through the empty barrel. The final view matches the opening.',
     'What other part of a fire hydrant have you wondered about?'),
    ('power-line-damper', 'Why a Power Line Has a Dumbbell Hanging From It',
     'why-a-power-line-has-a-dumbbell-hanging-from-it',
     'Matching marks point out the centers of both wires during the simulated tap test. The cut returns to the opening view.',
     'Where have you spotted one of these dumbbells on a power line?'),
    ('escalator', 'Why the Teeth on an Escalator Move',
     'why-the-teeth-on-an-escalator-move-brake-close-up',
     'The final replay shows the yellow comb plate move and the steps stop. The cut returns to the original landing view.',
     'What other part of an escalator should we look inside next?'),
    ('guardrail', 'Why This Guardrail Has a Box That Eats Steel',
     'why-this-guardrail-has-a-box-that-eats-steel-revised',
     'The watch cue follows the steel strip as the car slows. The closing shot moves in toward the box and returns to the opening view.',
     'What other piece of roadside hardware has made you wonder how it works?'),
)


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def html(markdown):
    parser=MarkdownIt()

    def local_links(tokens):
        for token in tokens:
            href=token.attrGet('href')
            if href:
                decoded=unquote(href)
                prefix=CHANNEL.as_posix()+'/'
                if decoded.lower().startswith(prefix.lower()):
                    token.attrSet('href',quote(decoded[len(prefix):],safe='/#'))
                elif re.match(r'^[A-Za-z]:/',decoded):
                    token.attrSet('href','file:///'+quote(decoded,safe=':/#'))
            if token.children:
                local_links(token.children)

    tokens=parser.parse(markdown)
    local_links(tokens)
    body=parser.renderer.render(tokens,parser.options,{})
    return ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>The Motion LAB publishing notes</title>'
            '<style>body{font:16px/1.55 system-ui,sans-serif;margin:2rem auto;padding:0 1.25rem;'
            'max-width:68rem;color:#172534;background:#fafafa}h2{border-top:1px solid #d1dae2;padding-top:1rem}'
            'a{color:#174ea6}pre{overflow:auto;background:#edf2f5;padding:1rem}blockquote{margin-left:0;'
            'border-left:3px solid #577b9c;padding-left:1rem}li{margin:.35rem 0}</style></head>'
            f'<body><main>{body}</main></body></html>\n')


def entry_text(entry,key,slug,change,comment,stats):
    new_note=(f'- Ending revision. {change}\n'
              f'- Updated master runs {stats["seconds"]:.2f}s. Full decode and narration sync passed. '
              f'Mix {stats["lufs"]:.1f} LUFS and {stats["dbtp"]:.1f} dBTP.\n'
              f'- Pinned comment draft. {comment}')
    if key=='escalator':
        old=re.compile(r'^- \[MP4 with brake close-up\].*$',re.M)
        path=CHANNEL.as_posix()
        replacement=(f'- [Revised MP4](<{path}/{slug}.mp4>) · '
                     f'[Matching English captions](<{path}/captions/{slug}.srt>)\n{new_note}')
    elif key=='guardrail':
        old=re.compile(r'^- 26\.60s\. The moving phone-size picture review passed\..*$',re.M)
        replacement=new_note
    else:
        old=re.compile(r'^- Mode B, 9:16, \d+\.\d+s\. Cover frame .*$',re.M)
        match=old.search(entry)
        if not match:
            raise RuntimeError(f'Missing timing entry for {key}.')
        replacement=re.sub(r'9:16, \d+\.\d+s\.',f'9:16, {stats["seconds"]:.2f}s.',match.group())+'\n'+new_note
    result,count=old.subn(lambda _:replacement,entry)
    if count!=1:
        raise RuntimeError(f'Missing or ambiguous publishing entry for {key}.')
    return result


def prepare():
    backup=STAGE/'previous-output'
    backup.mkdir(exist_ok=True)
    raw=(CHANNEL/LEDGER).read_bytes()
    original=raw.decode('utf-8-sig')
    updated=original
    mapping={}
    for key,title,slug,change,comment in SPECS:
        work=STAGE/key
        q=json.loads((work/'qa.json').read_text(encoding='utf-8'))
        assert q['full_decode']=='pass' and q['matched_loop_frame']
        pattern=re.compile(r'^## '+re.escape(title)+r'\r?\n.*?(?=^## |\Z)',re.M|re.S)
        match=pattern.search(updated)
        if not match:
            raise RuntimeError(f'Publishing heading missing for {title}.')
        before=match.group()
        after=entry_text(before.replace('\r\n','\n'),key,slug,change,comment,q)
        if '\r\n' in before:
            after=after.replace('\n','\r\n')
        updated=updated[:match.start()]+after+updated[match.end():]
        mapping[f'{slug}.mp4']=work/f'{slug}.mp4'
        mapping[f'captions/{slug}.srt']=work/'captions.srt'
    rendered=html(updated)
    for _,_,slug,_,comment in SPECS:
        assert f'href="{slug}.mp4"' in rendered
        assert f'href="captions/{slug}.srt"' in rendered
        assert comment in rendered
    (STAGE/LEDGER).write_bytes((('\ufeff' if raw.startswith(b'\xef\xbb\xbf') else '')+updated).encode('utf-8'))
    (STAGE/HTML).write_text(rendered,encoding='utf-8')
    mapping[LEDGER]=STAGE/LEDGER
    mapping[HTML]=STAGE/HTML
    manifest={}
    for rel,src in mapping.items():
        dst=CHANNEL/rel
        previous=backup/rel
        target_hash=digest(dst) if dst.is_file() else None
        if target_hash is not None:
            previous.parent.mkdir(parents=True,exist_ok=True)
            if previous.exists() and digest(previous)!=target_hash:
                raise RuntimeError(f'Existing backup differs for {rel}.')
            if not previous.exists():
                shutil.copy2(dst,previous)
            assert digest(previous)==target_hash
        manifest[rel]={'source':src.relative_to(STAGE).as_posix(),'new':digest(src),'original':target_hash}
    (STAGE/'delivery.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print(f'Prepared {len(manifest)} verified assets and publishing files.',flush=True)


def replace():
    channel=CHANNEL.resolve(strict=True)
    manifest=json.loads((STAGE/'delivery.json').read_text(encoding='utf-8'))
    expected={LEDGER,HTML}
    for _,_,slug,_,_ in SPECS:
        expected.update((f'{slug}.mp4',f'captions/{slug}.srt'))
    if set(manifest)!=expected:
        raise RuntimeError('Delivery contains unexpected targets.')
    staged=[]
    for rel,item in manifest.items():
        dst=(channel/rel).resolve()
        src=(STAGE/item['source']).resolve(strict=True)
        if not dst.is_relative_to(channel) or not src.is_relative_to(STAGE.resolve()):
            raise RuntimeError(f'Delivery path out of scope for {rel}.')
        existing=digest(dst) if dst.is_file() else None
        if existing==item['new']:
            continue
        if existing!=item['original'] or digest(src)!=item['new']:
            raise RuntimeError(f'The source or destination changed for {rel}.')
        staged.append((dst,dst.with_name(dst.name+'.retention-pending'),src,item['new']))
    for dst,tmp,src,checksum in staged:
        shutil.copyfile(src,tmp)
        if digest(tmp)!=checksum:
            raise RuntimeError(f'Copy verification failed for {dst.name}.')
    for dst,tmp,_,_ in staged:
        tmp.replace(dst)
    for rel,item in manifest.items():
        if digest(channel/rel)!=item['new']:
            raise RuntimeError(f'Final verification failed for {rel}.')
        print(f'Verified {channel/rel}',flush=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=('prepare','replace'))
    {'prepare':prepare,'replace':replace}[cli.parse_args().action]()
