# Annotator instructions: cross-article node review (v1, 2026-12-11)

You review nodes of knowledge graphs that language models built from sports news articles. Each node was created from mentions in two or more different articles. For each item you see the node name, the type the builder gave it, one or two contexts per article, and some of the node's relations.

Answer two separate questions per item. Judge from the contexts shown, not from what you know about the world. Work blind: you are not told which model built the graph or what any other annotator answered, and you must not look for that information.

A context line that starts with "(exact name not in this article; matched on ...)" or "(name not found in this article; ...)" means the builder rewrote the name. Use the passage shown to work out what the article was referring to.

## Question 1: identity

Do the articles refer to the same real-world thing with this node?

| Label | Meaning |
|---|---|
| SAME | Every article refers to the same real-world entity. Alias variants of one entity count as SAME |
| HOMONYM | The same name refers to different real-world entities in different articles (a surname shared by two players) |
| MIXED | Some articles share a referent and at least one refers to something else |
| METONYMY | The name is used for closely related but distinct things: a city in one article and that city's team in another, a club and its stadium |
| GENERIC | A kind term or document-relative phrase that refers to different things, or to no specific thing, across articles ("the team", "fans", "quarterback") |
| ARTIFACT | Not an entity at all: a verb or relation phrase, a sentence fragment, a formatting token |

## Question 2: admission

Judging the node's name string in its contexts, should it exist as an entity node? Ask in this order and stop at the first yes.

1. **JNK:** debris, a fragment, or meaningless. A bare date, number or amount is JNK.
2. **REF:** it only points back to something named elsewhere (a pronoun, "the club", "the visitors"). Give the antecedent if you can see it.
3. **CLS:** it contains a verb or a full proposition, chains several facts, or joins two entities in one name ("passes to", "scored twice in the second half", "Smith and Jones").
4. **ROLE:** a position or function, not who fills it ("the head coach", "a spokesperson", "goalkeeper").
5. **GEN:** a kind, category, plural or quantified set ("fans", "several clubs", "playoff games", "hamstring injury").
6. **SPC:** one identifiable real-world thing. Names win: a named instance is SPC even if it is long. A named event or competition ("the 2023 cup final") is SPC.

Use **UNS** only when the contexts are not enough to decide, and say why in the note. Aim for under 5% UNS.

## Illustrative examples (invented)

| Node | Contexts, shortened | Identity | Admission |
|---|---|---|---|
| Riverton FC | two match reports about the same club | SAME | SPC |
| Carter | a striker in one article, a different team's coach in another | HOMONYM | SPC |
| Riverton | the city in one article, its football club in another | METONYMY | SPC |
| Defense | each article talks about a different team's defense | GENERIC | GEN |
| the hosts | a different home team in each article | GENERIC | REF |
| Head Coach | different coaches in each article | GENERIC | ROLE |
| makes run to | a verb phrase | ARTIFACT | CLS |
| 27 | a number with no unit | ARTIFACT | JNK |
| Cup Final 2023 | the same named match in both articles | SAME | SPC |

The two questions are independent. A node can be SAME and still not SPC (a role phrase that happens to refer to one person in every article), or SPC and not SAME (a surname shared by two people).

## Output

One row per item, in the sheet's order:

`id, identity, admission, antecedent_if_REF, note`

`note` is at most 20 words and is required for UNS, HOMONYM, MIXED and METONYMY (say which referents you saw).
