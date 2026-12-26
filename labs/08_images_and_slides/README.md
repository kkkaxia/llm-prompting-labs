# Lab 8: pictures in one style and slides from a text

A series of pictures should look like one set, and slides made from a text should say what the text says. A program can check a part of both: a
drawing in SVG is a list of shapes with places and colours, and the numbers in a text are known before the slides are made.

![Drawings of eight subjects by Llama 3.1 8B in three rows. With the style in words every picture has other colours, with colour codes all use navy, cream and orange. Green frames mark the few drawings with the right parts](figure.png)

## A series of drawings

Two models drew 12 subjects as SVG code, 4 times each, with the same style given in three ways: in words ("navy blue and cream with one orange
accent"), in codes (`#1f3a5f`, `#fff6e5`, `#f28c28`, outline 4), and in codes with one finished drawing of an envelope as an example.

| Model and style | Colours in a series | Outline as asked | Right parts |
|---|---:|---:|---:|
| Llama 3.1 8B, words | 18 | 17% | 33% |
| Llama 3.1 8B, codes | 3.5 | 96% | 25% |
| Llama 3.1 8B, codes and example | 3 | 94% | 40% |
| Gemma 3 1B, words | 7 | 0% | 0% |
| Gemma 3 1B, codes | 4.3 | 0% | 0% |
| Gemma 3 1B, codes and example | 4 | 77% | 4% |

- With the style in words each picture gets its own navy and its own orange. Llama uses 18 colours in a series, and 3.5 when it is given codes.
- Gemma follows the colour codes at once, but draws the asked outline only after it has seen an example: 77% of drawings instead of 0%.
- One style does not mean right pictures. Llama gets the parts right in 40% of drawings at best (95% interval 17 to 65). With the example it
  always manages a target, a flag, a window and a face, and never a house, a cart, a bar chart, a die or a traffic light. This is 15 points more
  than with codes alone (2 to 29). Against the style in words the gain of 6 points is within noise.
- A model that gets the style in words cannot know the codes or the width of the outline, so in these rows only the number of colours and the
  parts say something about the model.

## Slides from a text

Ten short texts with six or seven numbers each were turned into 10 sets of five slides, 4 times. The reply is JSON, from which
[`slides.py`](../../src/promptlab/slides.py) builds a PPTX file. A program checks the form (five slides with three points of at most ten
words, a note of one or two sentences) and the numbers (every number of the text and no other). The rule "use only facts from the text"
stands in the prompt too, but a program cannot check it.

| Model and form | Proper JSON | No number missing | No number invented | Form and numbers right |
|---|---:|---:|---:|---:|
| Llama 3.1 8B, form described | 88% | 68% | 83% | 55% |
| Llama 3.1 8B, form forced by a schema | 100% | 85% | 93% | 80% |
| Gemma 3 1B, form described | 100% | 55% | 100% | 50% |
| Gemma 3 1B, form forced by a schema | 100% | 38% | 98% | 38% |

- A schema that Ollama forces on the reply takes care of the form. For Llama the share of sets with the right form and numbers grows by 25
  points (13 to 38). For Gemma nothing is gained: 88% of its sets have the right form without a schema, and it loses numbers from the text
  either way.
- **Right form and numbers do not mean that everything is true.** The 32 sets of Llama with a schema that passed the check were read against
  their texts, and 16 of them say something that the text contradicts or does not contain: "9 robots per pair" where all pairs share nine,
  "Trips run weekly", "exam anxiety decreased". The sentences are listed in [`made_up.json`](made_up.json). It was one reading, without
  general remarks and praise, so another reader may count a few more or fewer.
- A list of what is wrong, sent back to the model, is not a sure repair. Llama corrected half of its 8 bad sets, which is not more than
  another reply to the same text would give. Gemma corrected none of 25 and sent 10 of them back without a change.

[`slides.pptx`](slides.pptx) is one of the sets that passed the check, with speaker notes and a picture. It has such sentences too: "Boosts
confidence before exams" and "Well-rested students perform better" do not stand in the text.

## A picture from an image model

The desk was drawn by FLUX.1 schnell, asked for a flat illustration with the same three codes.

<img src="pictures/desk.png" width="360" alt="A desk with an open planner, books and an alarm clock in navy, cream and a little orange">

It looks right, but an image model does not keep to the codes. 29% of its pixels are near the navy of the prompt and 28% near the cream. Pixels
that an eye could hardly tell from one of the codes make up 2%. The most frequent colour is `#1d325c`, not `#1f3a5f`. Where a colour has to be
exact, a drawing made of shapes is the safer choice.

Four signs for a student club show another problem. The mark was fixed, a letter P with a terminal cursor, and only the style changed:

<img src="pictures/logo_flat.png" width="180" alt="Flat navy letter P with an orange bar"> <img src="pictures/logo_line.png" width="180" alt="A thin circle with a shape like a screwdriver, no letter"> <img src="pictures/logo_pixel.png" width="180" alt="Green pixel letter P on black with a faint text Science Club"> <img src="pictures/logo_badge.png" width="180" alt="Embroidered red badge with the letter P and misspelled words around it">

All prompts asked for one letter and no other text. The line drawing has no letter at all, the pixel one adds a faint "Science Club", and the
badge has misspelled words around its edge.

## How it was checked

- "Right parts" means exactly the asked shapes in the right places: a traffic light has one upright rectangle with three equal circles
  inside, one above another, and no shape reaches outside the picture (an outline may be cut at the edge). The rules are strict, they were
  tried on correct and on slightly changed drawings, and they do not say whether a picture is nice.
- A drawing is read as a list of shapes and painted by matplotlib. Code from a model is never opened in a browser.
- A number written as a word in the text, such as "two students", may stand on a slide as 2. The check compares only numbers, so an invented
  sentence without a number passes.
- The four signs and the desk are single pictures without repeats, so they are examples and not a measurement. Their prompts are in
  [`pictures/prompts.json`](pictures/prompts.json).

FLUX.1 schnell is published under Apache 2.0. The pictures here were made with it on Cloudflare Workers AI.

## Code

```bash
python labs/08_images_and_slides/run.py    # counts everything from the saved replies
python labs/08_images_and_slides/deck.py   # builds slides.pptx, needs python-pptx
```

The rules for the drawings are in [`src/promptlab/drawings.py`](../../src/promptlab/drawings.py).
