# Annotator instructions: cross-article node review (v1.1, 2026-12-14)

v1.1 keeps every label definition of v1 (`ANNOTATOR_INSTRUCTIONS_v1.md`, the text the model annotators used). It adds a step-by-step procedure, tie-break notes that follow from the v1 definitions, and worked examples. All examples are invented; none comes from the sheets.

You review nodes of knowledge graphs that language models built from sports news articles. Each node was created from mentions in two or more different articles. For each item you see the node name, the type the builder gave it, one or two contexts per article, and some of the node's relations. The human sheet shows all of this in the `node_and_contexts` column.

Answer two separate questions per item. Judge from the contexts shown, not from what you know about the world. Work blind: you are not told which model built the graph or what any other annotator answered, and you must not look for that information.

A context line that starts with "(exact name not in this article; matched on ...)" or "(name not found in this article; ...)" means the builder rewrote the name. Use the passage shown to work out what the article was referring to.

## How to label one item

1. **Read the node name and the contexts.** Ignore the builder's type; it is often wrong. The relations listed at the bottom show how the graph uses the node; use them only as a hint.
2. **For each article, write down in your head what the name refers to there.** One short phrase per article ("the club", "a striker named Carter", "nothing specific").
3. **Question 1 (identity):** compare those referents across the articles and pick one label.
4. **Question 2 (admission):** look at the name string itself and go down the ordered list. Stop at the first yes.
5. **Fill the row:** `identity`, `admission`, `antecedent_if_REF` (only for REF), `note` (required for UNS, HOMONYM, MIXED, METONYMY; at most 20 words), and `seconds` if your sheet has that column (time for this item, to the nearest 5 seconds; start timing when you begin reading the item).
6. **Do not go back** and change earlier rows after seeing later ones, and do not look up the articles or the entities.

Expect about one minute per item.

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

Tie-breaks for identity:

- **Two articles, two different referents:** HOMONYM. MIXED needs at least three articles, two of which share a referent.
- **A city name used for its team in every article:** SAME. METONYMY is only for a name whose sense changes between articles.
- **The name was rewritten by the builder** (the "matched on" line): judge what the passage refers to, not whether the strings match.
- **GENERIC or ARTIFACT?** GENERIC is a noun phrase for a kind of thing or a document-relative phrase. ARTIFACT is not a noun phrase for a thing at all (a verb phrase, fragment, number, formatting token).
- **A kind term that happens to mean the same thing everywhere** ("the league" always meaning one league): SAME for identity; admission is judged separately.

## Question 2: admission

Judging the node's name string in its contexts, should it exist as an entity node? Ask in this order and stop at the first yes.

1. **JNK:** debris, a fragment, or meaningless. A bare date, number or amount is JNK.
2. **REF:** it only points back to something named elsewhere (a pronoun, "the club", "the visitors"). Give the antecedent if you can see it.
3. **CLS:** it contains a verb or a full proposition, chains several facts, or joins two entities in one name ("passes to", "scored twice in the second half", "Smith and Jones").
4. **ROLE:** a position or function, not who fills it ("the head coach", "a spokesperson", "goalkeeper").
5. **GEN:** a kind, category, plural or quantified set ("fans", "several clubs", "playoff games", "hamstring injury").
6. **SPC:** one identifiable real-world thing. Names win: a named instance is SPC even if it is long. A named event or competition ("the 2023 cup final") is SPC.

Use **UNS** only when the contexts are not enough to decide, and say why in the note. Aim for under 5% UNS.

Tie-breaks for admission:

- **Judge the string, not the referent.** "the club" is REF even when you can tell which club it is; write that club in `antecedent_if_REF`.
- **A name with extra words** ("Riverton FC striker Dan Carter"): SPC if it still picks out one thing. If it joins two things that each deserve a node ("Carter and Hale"), CLS.
- **REF or GEN?** REF points at one particular thing through the text around it ("the visitors", "his former club"). GEN names a kind or a set with no particular member meant ("visiting teams", "clubs").
- **ROLE or GEN?** ROLE is a position one person or team fills ("head coach", "goalkeeper"). GEN is everything else that is a kind ("injuries", "fans").
- **A date, score, number or amount alone:** JNK. A named season or edition ("the 2023 season of the Northern League") is SPC.

## Worked examples (invented)

Each example is laid out like a sheet item, shortened, followed by the answer and the reasoning.

**Example 1: one entity under two spellings**

    Node name: Riverton FC
    - [doc-A] ...Riverton FC beat Calder Town 2-0 on Saturday to go top of the table...
    - [doc-B] (exact name not in this article; matched on "Riverton") ...Riverton have signed midfielder Tom Hale from Ashby United on a two-year deal...

Per article: the football club; the football club (it signs a player). Identity **SAME**. The string names one club: admission **SPC**.

**Example 2: a shared surname**

    Node name: Carter
    - [doc-A] ...Carter scored his ninth goal of the season for Riverton...
    - [doc-B] ...Ashby United coach Carter said his side had defended poorly...

Per article: a Riverton striker; the Ashby United coach. Two articles, two people: identity **HOMONYM**, note "striker at Riverton vs coach of Ashby United". The string is a person's name: admission **SPC**. A node can be SPC and still merge two people.

**Example 3: three articles, one differs**

    Node name: Hale
    - [doc-A] ...Hale completed his move from Ashby United...
    - [doc-B] ...new signing Hale started in midfield...
    - [doc-C] ...referee Hale showed two red cards in the second half...

Two articles share the midfielder, one is a referee: identity **MIXED**, note "midfielder in A and B, referee in C". Admission **SPC**.

**Example 4: city in one article, team in another**

    Node name: Riverton
    - [doc-A] ...flooding closed several roads in Riverton on Friday, delaying fans...
    - [doc-B] ...Riverton lost 1-0 away and drop to third...

Per article: the city; the club. Identity **METONYMY**, note "city in A, club in B". Admission **SPC**. If both articles had used "Riverton" for the club, identity would be SAME.

**Example 5: a kind term**

    Node name: Defense
    - [doc-A] ...the Calder Town defense conceded three times from set pieces...
    - [doc-B] ...Riverton's defense has kept five clean sheets in a row...

Per article: a different team's defense each time, and "Defense" names no particular one. Identity **GENERIC**. Not debris, not a pointer, no verb, not a position one person fills, but a kind: admission **GEN**.

**Example 6: a document-relative phrase**

    Node name: the hosts
    - [doc-A] ...the hosts took the lead through Carter after ten minutes... (the match is at Riverton)
    - [doc-B] ...the hosts were booed off at half-time... (the match is at Ashby)

Per article: Riverton; Ashby United. The phrase means something different in each text: identity **GENERIC**. The string only points at a team named elsewhere: admission **REF**, `antecedent_if_REF` = "Riverton FC (doc-A); Ashby United (doc-B)".

**Example 7: a position**

    Node name: Head Coach
    - [doc-A] ...the head coach refused to comment on the transfer...
    - [doc-B] ...Ashby are still looking for a new head coach...

Identity **GENERIC** (different or no particular coach). The string is a position, not who fills it: admission **ROLE**.

**Example 8: a verb phrase**

    Node name: makes run to
    - [doc-A] ...Hale makes run to the near post and heads wide...
    - [doc-B] ...Carter makes run to the edge of the area...

Not a noun phrase for a thing: identity **ARTIFACT**. It contains a verb: admission **CLS**.

**Example 9: a bare number**

    Node name: 27
    - [doc-A] ...his 27 league appearances this season...
    - [doc-B] ...27 minutes into the second half...

Identity **ARTIFACT**. A bare number: admission **JNK**.

**Example 10: same thing everywhere, but not a name**

    Node name: the league leaders
    - [doc-A] ...the league leaders, Riverton, travel to Ashby on Sunday...
    - [doc-B] ...Calder Town held the league leaders Riverton to a draw...

Per article: Riverton; Riverton. Identity **SAME**. The string only points at a club named beside it: admission **REF**, `antecedent_if_REF` = "Riverton FC". A node can be SAME and still not SPC.

**Example 11: a named event**

    Node name: Cup Final 2023
    - [doc-A] ...Carter scored the winner in the 2023 Cup Final...
    - [doc-B] ...their first trophy since the Cup Final 2023 defeat of Calder Town...

Identity **SAME**. A named event: admission **SPC**.

**Example 12: contexts are not enough**

    Node name: Morgan
    - [doc-A] ...Morgan was named on the bench...
    - [doc-B] ...a statement from Morgan is expected on Monday...

Nothing shows whether these are the same person. Identity **UNS**, note "no club or role given for Morgan in B". Admission **SPC** (it is a person's name either way).

## Summary table of the examples

| Node | Identity | Admission |
|---|---|---|
| Riverton FC | SAME | SPC |
| Carter | HOMONYM | SPC |
| Hale (three articles) | MIXED | SPC |
| Riverton | METONYMY | SPC |
| Defense | GENERIC | GEN |
| the hosts | GENERIC | REF |
| Head Coach | GENERIC | ROLE |
| makes run to | ARTIFACT | CLS |
| 27 | ARTIFACT | JNK |
| the league leaders | SAME | REF |
| Cup Final 2023 | SAME | SPC |
| Morgan | UNS | SPC |

The two questions are independent. A node can be SAME and still not SPC (a role phrase that happens to refer to one person in every article), or SPC and not SAME (a surname shared by two people).

## Output

One row per item, in the sheet's order:

`id, identity, admission, antecedent_if_REF, note` (plus `seconds` on the human sheet)

`note` is at most 20 words and is required for UNS, HOMONYM, MIXED and METONYMY (say which referents you saw).
