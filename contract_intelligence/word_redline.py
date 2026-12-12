"""Fail-closed DOCX tracked revisions for matching document structures."""
from copy import deepcopy
from datetime import datetime, timezone
import difflib
import re
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, BadZipFile
from lxml import etree

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
XML = 'http://www.w3.org/XML/1998/namespace'
D = 'word/document.xml'
def w(name): return '{%s}%s' % (W, name)


def read_doc(path):
    with ZipFile(path) as z:
        info = z.infolist()
        if len({i.filename for i in info}) != len(info): raise ValueError('duplicate ZIP entries are unsupported')
        if sum(i.file_size for i in info) > 20_000_000: raise ValueError('document exceeds uncompressed size limit')
        files = {i.filename: z.read(i) for i in info if not i.is_dir()}
    if D not in files: raise ValueError('not a supported DOCX package')
    banned = ('word/header', 'word/footer', 'word/comments', 'word/footnotes', 'word/endnotes', 'word/embeddings/', 'word/media/', '_xmlsignatures/')
    if any(name.startswith(banned) for name in files): raise ValueError('headers, footers, comments, notes, media, embedded objects and signed files are unsupported')
    parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False)
    root = etree.fromstring(files[D], parser)
    body = root.find(w('body'))
    if body is None: raise ValueError('missing document body')
    forbidden = ('ins','del','moveFrom','moveTo','rPrChange','pPrChange','sectPrChange','tblPrChange','trPrChange','tcPrChange','delText','instrText','fldChar','hyperlink','sdt','drawing','object','altChunk')
    if any(root.find('.//' + w(tag)) is not None for tag in forbidden):
        raise ValueError('existing revisions, links, fields, content controls and embedded objects are unsupported')
    if root.find('.//' + w('headerReference')) is not None or root.find('.//' + w('footerReference')) is not None:
        raise ValueError('headers and footers are unsupported')
    texts = root.findall('.//' + w('t'))
    for node in texts:
        run = node.getparent()
        if run.tag != w('r') or run.getparent().tag != w('p'):
            raise ValueError('text outside ordinary paragraph runs is unsupported')
        children = list(run)
        if sum(c.tag == w('t') for c in children) != 1 or any(c.tag not in (w('rPr'), w('t')) for c in children):
            raise ValueError('mixed text and non-text runs are unsupported')
    if not texts: raise ValueError('document has no supported text')
    return files, root, texts


def redline_word(baseline, revised, output, author='Contract Intelligence'):
    baseline, revised, output = map(Path, (baseline, revised, output))
    if output.resolve() in (baseline.resolve(), revised.resolve()): raise ValueError('output must differ from both inputs')
    try:
        a, root, texts = read_doc(baseline)
        b, root2, texts2 = read_doc(revised)
    except (BadZipFile, etree.XMLSyntaxError) as exc:
        raise ValueError('invalid or malformed DOCX file') from exc
    ignored = {D, 'docProps/core.xml'}
    if {k:v for k,v in a.items() if k not in ignored} != {k:v for k,v in b.items() if k not in ignored}:
        raise ValueError('documents differ in unsupported package content or formatting')
    if len(texts) != len(texts2): raise ValueError('different run or paragraph structure is unsupported')
    old = [x.text or '' for x in texts]; new = [x.text or '' for x in texts2]
    # Require identical markup, paragraph boundaries, table layout, and run properties.
    for node in texts + texts2: node.text = ''
    if etree.tostring(root, method='c14n') != etree.tostring(root2, method='c14n'):
        raise ValueError('documents differ in unsupported layout, formatting or run structure')
    if old == new: raise ValueError('documents contain identical text')
    revision_id = 0
    timestamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    for node, previous, replacement in zip(texts, old, new):
        if previous == replacement:
            node.text = previous; continue
        original_run = node.getparent(); parent = original_run.getparent(); index = parent.index(original_run)
        run_properties = original_run.find(w('rPr'))
        def make_run(text, deleted=False):
            run = etree.Element(w('r'), attrib=dict(original_run.attrib))
            if run_properties is not None: run.append(deepcopy(run_properties))
            child = etree.SubElement(run, w('delText') if deleted else w('t'))
            child.set('{%s}space' % XML, 'preserve'); child.text = text
            return run
        left, right = re.findall(r'\s+|\S+', previous), re.findall(r'\s+|\S+', replacement)
        for op, i, j, k, l in difflib.SequenceMatcher(None, left, right, autojunk=False).get_opcodes():
            additions = []
            if op == 'equal': additions.append(make_run(''.join(left[i:j])))
            for tag, value in ([('del',''.join(left[i:j]))] if op in ('delete','replace') else []) + ([('ins',''.join(right[k:l]))] if op in ('insert','replace') else []):
                revision = etree.Element(w(tag), {w('id'):str(revision_id), w('author'):author, w('date'):timestamp})
                revision_id += 1; revision.append(make_run(value, tag == 'del')); additions.append(revision)
            for item in additions: parent.insert(index, item); index += 1
        parent.remove(original_run)
    a[D] = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)
    with output.open('xb') as raw:
        with ZipFile(raw, 'w', ZIP_DEFLATED) as z:
            for name, content in a.items(): z.writestr(name, content)
    return revision_id
