#!/usr/bin/env node
/**
 * Static extractor for the Live City report: parses TypeScript / TSX / JS files with the TypeScript compiler API and prints one JSON
 * document { files: [...] } describing, per file, its header comment, imports, and every top-level symbol (function, class + members,
 * interface, type alias, constant, test case) with line range, signature, doc comment and source text.
 *
 *   node scripts/report/extract_ts.mjs <repoRoot> <relPath> [<relPath> ...]   > extract.json
 *
 * It only reads files; it never executes them.
 */
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import ts from "typescript";

const root = resolve(process.argv[2]);
const rels = process.argv.slice(3);

function cleanDoc(raw) {
  return raw
    .replace(/^\/\*\*?/, "")
    .replace(/\*\/$/, "")
    .split("\n")
    .map((l) => l.replace(/^\s*\* ?/, ""))
    .join("\n")
    .trim();
}

function leadingDoc(text, pos) {
  const ranges = ts.getLeadingCommentRanges(text, pos) ?? [];
  if (!ranges.length) return "";
  // the closest comment block(s) before the node: take trailing run of comments
  const out = [];
  for (let i = ranges.length - 1; i >= 0; i--) {
    const r = ranges[i];
    const c = text.slice(r.pos, r.end);
    if (c.startsWith("/*")) {
      out.unshift(cleanDoc(c));
      break;
    }
    out.unshift(c.replace(/^\/\/ ?/, ""));
  }
  return out.join("\n").trim();
}

function lineOf(sf, pos) {
  return sf.getLineAndCharacterOfPosition(pos).line + 1;
}

function sigOf(sf, node, bodyStartNode) {
  const start = node.getStart(sf);
  const end = bodyStartNode ? bodyStartNode.getStart(sf) : node.getEnd();
  return sf.text.slice(start, end).replace(/\s+/g, " ").trim().replace(/\{$/, "").trim();
}

function modifiers(node) {
  const m = ts.canHaveModifiers(node) ? ts.getModifiers(node) ?? [] : [];
  return m.map((x) => ts.SyntaxKind[x.kind].replace("Keyword", "").toLowerCase());
}

function sym(sf, node, kind, name, extra = {}) {
  const text = sf.text;
  return {
    kind,
    name,
    exported: modifiers(node).includes("export") || !!extra.exported,
    line0: lineOf(sf, node.getStart(sf)),
    line1: lineOf(sf, node.getEnd()),
    doc: leadingDoc(text, node.getFullStart()),
    signature: extra.signature ?? sigOf(sf, node, node.body),
    code: node.getText(sf),
    ...extra.more,
  };
}

function classMembers(sf, cls) {
  const out = [];
  for (const m of cls.members) {
    const mods = modifiers(m);
    const vis = mods.find((x) => ["private", "protected", "public"].includes(x)) ?? "public";
    if (ts.isConstructorDeclaration(m)) out.push({ ...sym(sf, m, "constructor", "constructor"), vis });
    else if (ts.isMethodDeclaration(m) || ts.isGetAccessor(m) || ts.isSetAccessor(m)) {
      const nm = m.name.getText(sf);
      const kind = ts.isGetAccessor(m) ? "getter" : ts.isSetAccessor(m) ? "setter" : "method";
      out.push({ ...sym(sf, m, kind, nm), vis, static: mods.includes("static") });
    } else if (ts.isPropertyDeclaration(m)) {
      const nm = m.name.getText(sf);
      out.push({ ...sym(sf, m, "property", nm, { signature: sigOf(sf, m, m.initializer) }), vis, static: mods.includes("static") });
    }
  }
  return out;
}

function describeFile(rel) {
  const abs = resolve(root, rel);
  const text = readFileSync(abs, "utf8");
  const kind = rel.endsWith(".tsx") ? ts.ScriptKind.TSX : rel.endsWith(".mjs") || rel.endsWith(".js") ? ts.ScriptKind.JS : ts.ScriptKind.TS;
  const sf = ts.createSourceFile(rel, text, ts.ScriptTarget.ES2022, true, kind);
  const imports = [];
  const symbols = [];
  const tests = [];
  let header = "";
  const first = sf.statements[0];
  if (first) {
    const raw = ts.getLeadingCommentRanges(text, 0) ?? [];
    if (raw.length) {
      const r = raw[0];
      const c = text.slice(r.pos, r.end);
      header = c.startsWith("/*") ? cleanDoc(c) : raw.map((x) => text.slice(x.pos, x.end).replace(/^\/\/ ?/, "")).join("\n").trim();
    }
  }
  for (const st of sf.statements) {
    if (ts.isImportDeclaration(st)) {
      imports.push({ from: st.moduleSpecifier.getText(sf).slice(1, -1), typeOnly: !!st.importClause?.isTypeOnly, names: st.importClause ? st.importClause.getText(sf).replace(/\s+/g, " ") : "" });
    } else if (ts.isFunctionDeclaration(st) && st.name) {
      symbols.push(sym(sf, st, "function", st.name.text));
    } else if (ts.isClassDeclaration(st) && st.name) {
      const heritage = (st.heritageClauses ?? []).map((h) => h.getText(sf)).join(" ");
      const s = sym(sf, st, "class", st.name.text, { signature: `class ${st.name.text}${heritage ? " " + heritage : ""}` });
      s.members = classMembers(sf, st);
      symbols.push(s);
    } else if (ts.isInterfaceDeclaration(st)) {
      const s = sym(sf, st, "interface", st.name.text, { signature: `interface ${st.name.text}` });
      s.members = st.members.map((m) => ({ kind: "field", name: m.name ? m.name.getText(sf) : "?", signature: m.getText(sf).replace(/\s+/g, " "), doc: leadingDoc(text, m.getFullStart()), line0: lineOf(sf, m.getStart(sf)) }));
      symbols.push(s);
    } else if (ts.isTypeAliasDeclaration(st)) {
      symbols.push(sym(sf, st, "type", st.name.text, { signature: sigOf(sf, st, null).slice(0, 400) }));
    } else if (ts.isVariableStatement(st)) {
      for (const d of st.declarationList.declarations) {
        const nm = d.name.getText(sf);
        const init = d.initializer;
        const isFn = init && (ts.isArrowFunction(init) || ts.isFunctionExpression(init));
        const s = sym(sf, st, isFn ? "function" : "const", nm, { signature: isFn ? sigOf(sf, st, init.body) : sigOf(sf, d, init) });
        symbols.push(s);
      }
    } else if (ts.isEnumDeclaration(st)) {
      symbols.push(sym(sf, st, "enum", st.name.text));
    } else if (ts.isExpressionStatement(st)) {
      // test(...) / await test("name", fn) in tools/*_test.ts
      let ex = st.expression;
      if (ts.isAwaitExpression(ex)) ex = ex.expression;
      if (ts.isCallExpression(ex) && ts.isIdentifier(ex.expression) && ["test", "t", "it"].includes(ex.expression.text) && ex.arguments[0] && ts.isStringLiteralLike(ex.arguments[0])) {
        tests.push({ name: ex.arguments[0].text, line0: lineOf(sf, st.getStart(sf)), line1: lineOf(sf, st.getEnd()), code: st.getText(sf) });
      }
    } else if (ts.isExportDeclaration(st)) {
      symbols.push(sym(sf, st, "reexport", st.getText(sf).slice(0, 80), { exported: true, signature: st.getText(sf).replace(/\s+/g, " ").slice(0, 300) }));
    }
  }
  return { path: rel, loc: text.split("\n").length, bytes: Buffer.byteLength(text), header, imports, symbols, tests };
}

const files = rels.map(describeFile);
process.stdout.write(JSON.stringify({ files }));
