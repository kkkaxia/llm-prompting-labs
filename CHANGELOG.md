# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), versions follow [SemVer](https://semver.org/).

## [1.0.0] - 2026-12-25

### Changed

- The scripts became one package, `promptlab`, with a script, a page and saved numbers for every lab.
- One interface asks a local model, Ollama or Groq. Every setting is given openly, so no program adds its own.
- Models are compared on labelled questions with repeated replies. The first version compared them on one question and one reply each, with marks
  given by eye.
- The experiments run on small open models. Groq needs a key, so its client is tested only on prepared replies.

### Fixed

- Lab 1: conclusions about temperature came from one reply at each temperature. Now every question gets ten,
  and four on a second, larger model.
- Lab 1: "temperature 0 is deterministic" was not checked. Asked again in the same way, 100 replies of 100 are
  identical, but only 86 when the questions are asked one by one and 85 on the processor instead of the graphics card.
- Lab 2: the cloud model was asked at temperature 0.7 and the local one with the settings that Ollama adds by itself (temperature 0.8, top-k 40,
  top-p 0.9). Now all models get the same settings.
- Lab 2: the time of the first local reply included loading the model, about 1.1 s of 4.8 s on this computer. The two are now measured
  separately.
- Lab 3: the script compared Polish and English by the token count of the whole request, which includes 67 hidden tokens. For its own pair of
  sentences the ratio was 1.14 instead of 2.43. On 1012 pairs it is 1.64.
- Lab 3: example prices replaced with the price list from 24 December 2026. Input costs 0.33 USD instead of 0.15 USD for a million tokens.

### Added

- Lab 4: four ways of asking, chosen on one part of the questions and measured on another, on two models.
- All replies of the models in `answers/`, with the version of the weights and of the programs.
- 95% intervals for every difference, checked on simulated answers with a known difference.
- A table of the models with versions and licences, and a page about the saved replies.
- `docs/temperature.gif` and `notebooks/tour.ipynb`.
- Tests that need no model, no key and no network, and a test that every saved number follows from the saved replies.
- README in English and Polish.

## [0.1.0] - 2026-12-02

- Scripts for two labs from the course: temperature, cloud model against local model, tokens and cost.
