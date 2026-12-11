// Liten markdown-läsare för Kursappen: rubriker, stycken, listor, tabeller, kod, citat, bilder och länkar.
// Länkar till andra .md-filer och övningsmappar öppnas i appen. Bilder och filer hämtas från /fil/.
(function () {
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const TILLATEN_HTML = /^\s*<\/?(details|summary)(\s[^>]*)?>\s*$/i;

  // "05-egen/README.md" + "../guider/x.md" -> "guider/x.md"
  function los(bas, href) {
    const delar = bas ? bas.split("/").slice(0, -1) : [];
    for (const d of href.split("/")) {
      if (d === "" || d === ".") continue;
      if (d === "..") delar.pop(); else delar.push(d);
    }
    return delar.join("/");
  }

  // Vart en länk ska gå: { href, extern }
  function lankmal(bas, href, ovningsmappar) {
    if (/^(https?:|mailto:)/i.test(href)) return { href, extern: true };
    if (href.startsWith("#")) return { href: "#", ankare: href.slice(1) };
    const [vag, ankare] = href.split("#");
    let mal = los(bas, decodeURIComponent(vag));
    const mapp = mal.replace(/\/README\.md$/i, "").replace(/\/$/, "");
    if (ovningsmappar[mapp]) return { href: "#ovning/" + ovningsmappar[mapp], ankare };
    if (/\.md$/i.test(mal)) return { href: "#las/" + mal, ankare };
    if (vag.endsWith("/") || !/\.[a-z0-9]+$/i.test(mal.split("/").pop()) && !/Dockerfile$/.test(mal)) {
      return { href: "#las/" + (mal ? mal + "/" : "") + "README.md", ankare };
    }
    return { href: "#fil/" + mal, ankare };
  }

  function inline(text, bas, ovningsmappar) {
    // Kodspann först, så att inget inuti dem tolkas
    const kod = [];
    text = text.replace(/`([^`]+)`/g, (_, k) => { kod.push(k); return `\u0000${kod.length - 1}\u0000`; });
    text = esc(text);
    text = text.replace(/!\[([^\]]*)\]\(([^)\s]+)(?:\s+&quot;[^&]*&quot;)?\)/g, (_, alt, src) => {
      const url = /^https?:/i.test(src) ? src : "/fil/" + los(bas, src.replace(/&amp;/g, "&"));
      return `<img src="${url}" alt="${alt}" loading="lazy">`;
    });
    text = text.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (_, t, href) => {
      const m = lankmal(bas, href.replace(/&amp;/g, "&"), ovningsmappar);
      return m.extern ? `<a href="${m.href}" target="_blank" rel="noopener">${t}</a>`
        : `<a href="${m.href}"${m.ankare ? ` data-ankare="${esc(m.ankare)}"` : ""}>${t}</a>`;
    });
    text = text.replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>").replace(/(^|[^*\w])\*([^*\s][^*]*)\*/g, "$1<i>$2</i>")
      .replace(/(^|\W)_([^_\s][^_]*)_(?=\W|$)/g, "$1<i>$2</i>").replace(/&lt;br&gt;/g, "<br>");
    return text.replace(/\u0000(\d+)\u0000/g, (_, i) => `<code>${esc(kod[+i])}</code>`);
  }

  const slug = (s) => s.toLowerCase().replace(/<[^>]+>/g, "").replace(/[^\wåäö\- ]/g, "").trim().replace(/\s+/g, "-");

  function render(md, bas, ovningsmappar = {}) {
    const rader = md.replace(/\r\n?/g, "\n").split("\n");
    const ut = [];
    let i = 0;
    const il = (t) => inline(t, bas, ovningsmappar);
    while (i < rader.length) {
      const rad = rader[i];
      // kodblock
      const staket = rad.match(/^\s*(```|~~~)\s*([\w+-]*)/);
      if (staket) {
        const kod = [];
        i++;
        while (i < rader.length && !rader[i].trim().startsWith(staket[1])) kod.push(rader[i++]);
        i++;
        ut.push(`<pre><code>${esc(kod.join("\n"))}</code></pre>`);
        continue;
      }
      if (!rad.trim()) { i++; continue; }
      if (TILLATEN_HTML.test(rad)) { ut.push(rad.trim()); i++; continue; }
      const summary = rad.match(/^\s*<summary>(.*)<\/summary>\s*$/i);
      if (/^\s*<details>\s*<summary>/i.test(rad)) {
        const s = rad.match(/<summary>(.*?)<\/summary>/i);
        ut.push(`<details><summary>${il(s ? s[1] : "Mer")}</summary>`); i++; continue;
      }
      if (summary) { ut.push(`<summary>${il(summary[1])}</summary>`); i++; continue; }
      const h = rad.match(/^(#{1,6})\s+(.*?)\s*#*\s*$/);
      if (h) {
        const n = h[1].length;
        ut.push(`<h${n} id="${slug(h[2])}">${il(h[2])}</h${n}>`);
        i++;
        continue;
      }
      if (/^\s*(---+|\*\*\*+|___+)\s*$/.test(rad)) { ut.push("<hr>"); i++; continue; }
      // tabell
      if (rad.trim().startsWith("|") && i + 1 < rader.length && /^\s*\|?\s*:?-{2,}/.test(rader[i + 1])) {
        const celler = (r) => r.trim().replace(/^\|/, "").replace(/\|$/, "").split(/(?<!\\)\|/).map((c) => c.trim().replace(/\\\|/g, "|"));
        const huvud = celler(rad);
        i += 2;
        const kropp = [];
        while (i < rader.length && rader[i].trim().startsWith("|")) kropp.push(celler(rader[i++]));
        ut.push(`<div class="tabell"><table><thead><tr>${huvud.map((c) => `<th>${il(c)}</th>`).join("")}</tr></thead><tbody>`
          + kropp.map((r) => `<tr>${r.map((c) => `<td>${il(c)}</td>`).join("")}</tr>`).join("") + "</tbody></table></div>");
        continue;
      }
      // citat
      if (/^\s*>/.test(rad)) {
        const c = [];
        while (i < rader.length && /^\s*>/.test(rader[i])) c.push(rader[i++].replace(/^\s*>\s?/, ""));
        ut.push(`<blockquote>${render(c.join("\n"), bas, ovningsmappar)}</blockquote>`);
        continue;
      }
      // listor (med indrag för underlistor och kodblock i listor)
      if (/^\s*([-*+]|\d+[.)])\s+/.test(rad)) {
        const block = [];
        while (i < rader.length && (rader[i].trim() === "" ? (i + 1 < rader.length && /^\s+\S|^\s*([-*+]|\d+[.)])\s+/.test(rader[i + 1])) : /^\s*([-*+]|\d+[.)])\s+|^\s{2,}\S|^\s*(```|~~~)/.test(rader[i]))) {
          block.push(rader[i++]);
        }
        ut.push(lista(block, bas, ovningsmappar));
        continue;
      }
      // stycke
      const stycke = [];
      while (i < rader.length && rader[i].trim() && !/^(#{1,6}\s|\s*(```|~~~)|\s*>|\s*([-*+]|\d+[.)])\s+|\s*\|)/.test(rader[i]) && !TILLATEN_HTML.test(rader[i])) {
        stycke.push(rader[i++]);
      }
      if (!stycke.length) { ut.push(`<p>${il(rader[i++])}</p>`); continue; }
      ut.push(`<p>${stycke.map(il).join(" ")}</p>`);
    }
    return ut.join("\n");
  }

  function lista(block, bas, ovningsmappar) {
    const indrag = (r) => r.match(/^\s*/)[0].length;
    const bas0 = indrag(block[0]);
    const numrerad = /^\s*\d+[.)]/.test(block[0]);
    const punkter = [];
    for (const r of block) {
      if (indrag(r) === bas0 && /^\s*([-*+]|\d+[.)])\s+/.test(r)) punkter.push([r.replace(/^\s*([-*+]|\d+[.)])\s+/, "")]);
      else if (punkter.length) punkter[punkter.length - 1].push(r.length > bas0 ? r.slice(Math.min(indrag(r), bas0 + 3)) : r);
    }
    const tagg = numrerad ? "ol" : "ul";
    return `<${tagg}>` + punkter.map((p) => {
      const [forsta, ...resten] = p;
      const inre = resten.length ? render(resten.join("\n"), bas, ovningsmappar) : "";
      return `<li>${inline(forsta, bas, ovningsmappar)}${inre}</li>`;
    }).join("") + `</${tagg}>`;
  }

  window.Markdown = { render, los };
})();
