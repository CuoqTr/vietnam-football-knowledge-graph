#set document(title: [Mạng quan hệ bóng đá Việt Nam — Chương 5–7])
#set page(paper: "a4", margin: (x: 23mm, y: 21mm), numbering: "1")
#set text(font: "Times New Roman", size: 12pt, lang: "vi")
#set par(justify: true, leading: 0.68em, spacing: 0.82em)
#set heading(numbering: "1.1.")
#show heading.where(level: 1): it => {
  pagebreak(weak: true)
  set text(size: 17pt, fill: rgb("16364b"))
  it
}
#show heading.where(level: 2): set text(size: 13pt, fill: rgb("16364b"))
#counter(heading).update(4)
#include "chapter5.typ"
#include "../chuong-6-7-neo4j.typ"
#include "../chuong-8-ket-luan.typ"
