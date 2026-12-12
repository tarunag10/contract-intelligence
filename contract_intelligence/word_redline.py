"""Conservative WordprocessingML revision generator for single plain paragraphs."""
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
    blocks = list(body)
    if len(blocks) != 2 or blocks[0].tag != w('p') or blocks[1].tag != w('sectPr'):
        raise ValueError('only a single paragraph without tables is supported')
    para = blocks[0]
    chunks = []
    for run in para:
        if run.tag != w('r') or any(child.tag != w('t') for child in run):
            raise ValueError('only unformatted plain-text runs are supported; revisions, links and fields are not supported')
        chunks.extend(t.text or '' for t in run)
    if any(x.tag in (w('headerReference'), w('footerReference')) for x in blocks[1]):
        raise ValueError('headers and footers are unsupported')
    return files, root, para, ''.join(chunks)


def redline_word(baseline, revised, output, author='Contract Intelligence'):
    baseline, revised, output = map(Path, (baseline, revised, output))
    if output.resolve() in (baseline.resolve(), revised.resolve()): raise ValueError('output must differ from both inputs')
    try:
        a, root, para, old = read_doc(baseline)
        b, root2, para2, new = read_doc(revised)
    except (BadZipFile, etree.XMLSyntaxError) as exc:
        raise ValueError('invalid or malformed DOCX file') from exc
    # All non-text XML and package parts must match; otherwise preservation cannot be proven.
    ignored = {D, 'docProps/core.xml'}
    if {k:v for k,v in a.items() if k not in ignored} != {k:v for k,v in b.items() if k not in ignored}:
        raise ValueError('documents differ in unsupported package content or formatting')
    for p in (para, para2):
        for child in list(p): p.remove(child)
    if etree.tostring(root, method='c14n') != etree.tostring(root2, method='c14n'):
        raise ValueError('documents differ in unsupported layout or paragraph metadata')
    if old == new: raise ValueError('documents contain identical text')
    left, right = re.findall(r'\s+|\S+', old), re.findall(r'\s+|\S+', new)
    revision_id = 0
    timestamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    def add_run(parent, text, deleted=False):
        run = etree.SubElement(parent, w('r')); node = etree.SubElement(run, w('delText') if deleted else w('t'))
        node.set('{%s}space' % XML, 'preserve'); node.text = text
    def add_revision(tag, text):
        nonlocal revision_id
        revision = etree.SubElement(para, w(tag), {w('id'):str(revision_id), w('author'):author, w('date'):timestamp})
        revision_id += 1; add_run(revision, text, tag == 'del')
    for op, i, j, k, l in difflib.SequenceMatcher(None, left, right, autojunk=False).get_opcodes():
        if op == 'equal': add_run(para, ''.join(left[i:j]))
        if op in ('delete','replace'): add_revision('del', ''.join(left[i:j]))
        if op in ('insert','replace'): add_revision('ins', ''.join(right[k:l]))
    a[D] = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)
    with output.open('xb') as raw:
        with ZipFile(raw, 'w', ZIP_DEFLATED) as z:
            for name, content in a.items(): z.writestr(name, content)
    return revision_id
