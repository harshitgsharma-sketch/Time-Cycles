# Working paper (draft)

`working-paper.md` is a draft write-up of the whole project. It has not been submitted anywhere; the owner decides if and where it goes.

The tables and key numbers sit between `<!-- BEGIN:… -->` and `<!-- END:… -->` markers. They are generated from the repository's results by `build.py`, so no number in them is typed by hand:

```bash
.venv/bin/python paper/build.py          # refresh the generated blocks
.venv/bin/python paper/build.py --check  # what tests/test_paper.py runs
```

Before submission:
- add the author line;
- check the references against the published versions;
- decide whether the creator section, which names public figures, belongs in an academic version.
