"""Fail-closed DOCX tracked revisions for matching paragraph and table structures."""
from copy import deepcopy
from datetime import datetime, timezone
import difflib
import os
from collections import Counter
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
        if len(info) > 256 or any(i.flag_bits & 1 or i.compress_type not in (0, 8) for i in info):
            raise ValueError('unsupported DOCX package size, compression or encryption')
        if len({i.filename.casefold() for i in info}) != len(info): raise ValueError('duplicate ZIP entries are unsupported')
        if sum(i.file_size for i in info) > 20_000_000: raise ValueError('document exceeds uncompressed size limit')
        files = {i.filename: z.read(i) for i in info if not i.is_dir()}
    if D not in files: raise ValueError('not a supported DOCX package')
    banned = ('word/comments', 'word/footnotes', 'word/endnotes', 'word/embeddings/', 'word/media/', '_xmlsignatures/')
    if any(name.startswith(banned) for name in files): raise ValueError('comments, notes, media, embedded objects and signed files are unsupported')
    # The direct file API must not copy active content or remote links even
    # when identical in both controls. These checks also apply outside the UI.
    for name, content in files.items():
        if name == 'docProps/thumbnail.jpeg':
            continue
        if (not name.endswith(('.xml', '.rels')) or name.startswith('/') or '\\' in name
                or '..' in name.split('/') or ':' in name):
            raise ValueError('unsupported package part')
        part = etree.fromstring(content, etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False))
        if part.getroottree().docinfo.doctype:
            raise ValueError('unsupported package document type')
        if name.endswith('.rels') and any(
            node.get('TargetMode', 'Internal') != 'Internal' or ':' in node.get('Target', '')
            or '\\' in node.get('Target', '') or node.get('Target', '').startswith('/')
            for node in part
        ):
            raise ValueError('External relationships are unsupported')
    if b'application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml' not in files.get('[Content_Types].xml', b''):
        raise ValueError('unsupported package content type')
    root = etree.fromstring(files[D], etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False))
    body = root.find(w('body'))
    if body is None: raise ValueError('missing document body')
    # Matching XML on both sides can still carry earlier table revisions.
    # Reject them before assigning new revision IDs or rebuilding body runs.
    forbidden = (
        'ins', 'del', 'moveFrom', 'moveTo', 'rPrChange', 'pPrChange', 'sectPrChange',
        'tblPrChange', 'trPrChange', 'tcPrChange', 'cellIns', 'cellDel', 'cellMerge',
        'tblGridChange', 'tblPrExChange', 'delText', 'instrText', 'fldChar', 'hyperlink',
        'sdt', 'drawing', 'object', 'altChunk',
    )
    # Header and footer parts are preserved byte-for-byte and are not compared for edits.
    for name, content in files.items():
        if name.startswith(('word/header', 'word/footer')) and name.endswith('.xml'):
            part = etree.fromstring(content, etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False))
            if any(part.find('.//' + w(tag)) is not None for tag in forbidden):
                raise ValueError('existing revisions or unsupported content in headers and footers')
    if any(root.find('.//' + w(tag)) is not None for tag in forbidden):
        raise ValueError('existing revisions, links, fields, content controls and embedded objects are unsupported')
    paragraphs = body.findall('.//' + w('p'))
    if not paragraphs: raise ValueError('document has no supported paragraphs')
    parsed = []
    for para in paragraphs:
        if any(child.tag not in (w('pPr'),w('r')) for child in para):
            raise ValueError('paragraph contains unsupported non-text content')
        pieces = []
        for run in para.findall(w('r')):
            children = list(run)
            if sum(c.tag == w('t') for c in children) != 1 or any(c.tag not in (w('rPr'),w('t')) for c in children):
                raise ValueError('mixed or empty text runs are unsupported')
            node = run.find(w('t')); text = node.text or ''
            if not text: raise ValueError('empty text runs are unsupported')
            props = run.find(w('rPr'))
            signature = (tuple(sorted(run.attrib.items())), etree.tostring(props,method='c14n') if props is not None else b'')
            pieces.append((text, signature, dict(run.attrib), deepcopy(props) if props is not None else None))
        parsed.append(pieces)
    return files, root, paragraphs, parsed


def _opcodes(left, right, replacements):
    if replacements is None:
        if left == right:
            # Still compare character styles and re-emit unchanged text.
            yield 'equal', 0, len(left), 0, len(right)
            return
        yield from difflib.SequenceMatcher(None, left, right, autojunk=False).get_opcodes()
        return
    # Pin the diff to the caller's original text intervals. A whole-paragraph
    # alignment could otherwise attribute an edit to a repeated neighbouring word.
    i = k = 0
    for start, stop, replacement in replacements:
        if not i <= start < stop <= len(left) or not replacement:
            raise ValueError('Invalid scoped Word edit')
        new_start = k + start - i
        new_stop = new_start + len(replacement)
        if left[i:start] != right[k:new_start] or right[new_start:new_stop] != replacement:
            raise ValueError('Unexpected change outside scoped Word edit')
        yield 'equal', i, start, k, new_start
        for op, a, b, c, d in difflib.SequenceMatcher(
                None, left[start:stop], replacement, autojunk=False).get_opcodes():
            yield op, start + a, start + b, new_start + c, new_start + d
        i, k = stop, new_stop
    if left[i:] != right[k:]:
        raise ValueError('Unexpected change outside scoped Word edit')
    yield 'equal', i, len(left), k, len(right)


def redline_word(baseline, revised, output=None, author='Contract Intelligence', *, _scope=None):
    baseline, revised = map(Path, (baseline, revised))
    if output is not None:
        output = Path(output)
        if output.resolve() in (baseline.resolve(), revised.resolve()): raise ValueError('output must differ from both inputs')
    try:
        a, root, paras, old_runs = read_doc(baseline)
        b, root2, paras2, new_runs = read_doc(revised)
    except (BadZipFile, etree.XMLSyntaxError) as exc:
        raise ValueError('invalid or malformed DOCX file') from exc
    ignored = {D, 'docProps/core.xml'}
    if {k:v for k,v in a.items() if k not in ignored} != {k:v for k,v in b.items() if k not in ignored}:
        raise ValueError('documents differ in unsupported package content or formatting')
    if len(paras) != len(paras2): raise ValueError('different paragraph structure is unsupported')
    for p in paras + paras2:
        for run in p.findall(w('r')): p.remove(run)
    if etree.tostring(root, method='c14n') != etree.tostring(root2, method='c14n'):
        raise ValueError('documents differ in unsupported layout or paragraph structure')
    if old_runs == new_runs: raise ValueError('documents contain identical text and formatting')
    old_text = [''.join(run[0] for run in runs) for runs in old_runs]
    new_text = [''.join(run[0] for run in runs) for runs in new_runs]
    if any(len(text) > 4000 for text in old_text + new_text): raise ValueError('paragraph exceeds 4000 character comparison limit')
    old_counts, new_counts = Counter(old_text), Counter(new_text)
    old_positions = {text:i for i,text in enumerate(old_text) if text and old_counts[text] == 1}
    new_positions = {text:i for i,text in enumerate(new_text) if text and new_counts[text] == 1}
    if any(old_positions[text] != new_positions[text] for text in old_positions.keys() & new_positions.keys()):
        raise ValueError('moved paragraph alignment is unsupported')
    # Exact matches take the linear path above. Keep the existing quadratic
    # budget for changed text and explicitly scoped replacements.
    if sum(len(a) * len(b) for i, (a, b) in enumerate(zip(old_text, new_text, strict=False))
           if a != b or (_scope is not None and _scope.get(i))) > 8_000_000:
        raise ValueError('document exceeds comparison work limit')
    revision_id = 0
    timestamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    def flatten(runs):
        chars, styles = [], []
        for text, signature, attrs, props in runs:
            chars.extend(text); styles.extend([(signature, attrs, props)] * len(text))
        return ''.join(chars), styles
    for index, (para, left_runs, right_runs) in enumerate(zip(paras, old_runs, new_runs, strict=False)):
        left, left_styles = flatten(left_runs); right, right_styles = flatten(right_runs)
        # ponytail: bounded quadratic comparison; replace with a verified scalable diff for longer clauses.
        if max(len(left), len(right)) > 4000: raise ValueError('paragraph exceeds 4000 character comparison limit')
        def emit(text, styles, tag=None, para=para):
            nonlocal revision_id
            start = 0
            while start < len(text):
                end = start + 1
                while end < len(text) and styles[end][0] == styles[start][0]: end += 1
                parent = para
                if tag:
                    parent = etree.SubElement(para, w(tag), {w('id'):str(revision_id), w('author'):author, w('date'):timestamp})
                    revision_id += 1
                run = etree.SubElement(parent, w('r'), attrib=styles[start][1])
                if styles[start][2] is not None: run.append(deepcopy(styles[start][2]))
                node = etree.SubElement(run, w('delText') if tag == 'del' else w('t'))
                node.set('{%s}space' % XML, 'preserve'); node.text = text[start:end]
                start = end
        edits = None if _scope is None else _scope.get(index, [])
        for op, i, j, k, l in _opcodes(left, right, edits):
            if op == 'equal':
                if [x[0] for x in left_styles[i:j]] != [x[0] for x in right_styles[k:l]]:
                    raise ValueError('formatting changes in unchanged text are unsupported')
                emit(left[i:j], left_styles[i:j])
            if op in ('delete','replace'): emit(left[i:j], left_styles[i:j], 'del')
            if op in ('insert','replace'): emit(right[k:l], right_styles[k:l], 'ins')
    if not revision_id: raise ValueError('documents contain no text changes')
    if output is None:
        return revision_id
    a[D] = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)
    fd = os.open(str(output), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, 'wb') as raw:
            with ZipFile(raw, 'w', ZIP_DEFLATED) as z:
                for name, content in a.items(): z.writestr(name, content)
    except BaseException:
        output.unlink(missing_ok=True)
        raise
    return revision_id
