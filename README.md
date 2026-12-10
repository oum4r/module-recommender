# Module recommender

A small tool that suggests which later modules a student may do well in, using the early marks of past students. It has a Python script and a web page that works from a table of rates, with no student data inside it.

Every mark in the example data is made up. The example describes no real student, module or course.

## How it works

There are two steps. No marks are uploaded anywhere.

1. **Staff set it up.** Put past students' marks in a spreadsheet and run the script on your own computer. It makes one small file of percentages, for example "of the students who did well in module X, 60% also did well in module Y". The marks never leave your computer.
2. **Students use the web page.** A student types in the marks they have so far and gets a list of later modules, showing how past students with similar strengths got on in each one.

Good to know:

- **Nothing a student types is saved or sent.** It stays in their browser and is gone when they close the page.
- **The page does not learn from students.** The percentages only change when staff run the script again with newer marks.
- **It needs past marks.** A department with no past marks cannot use it, and a later module that too few past students took shows as "not enough past students to say".

## Try it

```
python -m unittest discover -s tests
python recommender.py --marks example/marks.csv --modules example/modules.csv --rule own_average --student "M101=72,M102=55,M103=64,M104=70,M201=58,M202=75,M203=61,M204=66"
```

Then open `docs/index.html` in a browser. It needs only `docs/table.js` beside it and makes no network requests. Nothing typed into the page is stored or sent.

## The maths

Let X be an early module and Y a later module. A student "did well" in a module under one of two rules (the `--rule` option):

- `threshold`: the mark is at least the threshold (default 70).
- `own_average`: the mark is strictly above the mean of that student's own marks in the same stage (early marks are compared with the early mean, later marks with the later mean). A mark equal to the mean does not count.

From past students, for each X and Y:

```
support[X][Y] = students who did well in X and took Y
both[X][Y]    = students who did well in X and did well in Y
link[X][Y]    = both[X][Y] / support[X][Y]
```

`link[X][Y]` is written P(Y | X): of the students who did well in X and took Y, the share who did well in Y.

For each later module Y, the general rate is `well[Y] / takers[Y]`: the share of all students who took Y and did well in it.

For one student, each early module X gets a weight:

- `threshold`: `weight[X] = mark`, for each early mark at or above the threshold.
- `own_average`: `weight[X] = mark - (the student's early mean)`, for each early mark above that mean.

The score for Y uses only the early modules X that have a weight and where `support[X][Y] >= max(1, min_support)`:

```
score[Y] = sum(weight[X] * link[X][Y]) / sum(weight[X])
```

If no such X exists, the score is `None` ("not enough past students to say"). `min_support` defaults to 5, so a link resting on fewer than five students is left out. The general rate of Y is also withheld when fewer than `min_support` students took Y.

## For staff: using your own marks

1. Make a folder named `private/` in this repository. The `.gitignore` excludes it.
2. Copy `template/marks_template.csv` and `template/modules_template.csv` into `private/` and fill them in. In the marks file the first column is `student` (any row label), then one column per module code; leave a cell blank if the module was not taken. In the modules file give `code,title,stage`, where stage is `early` or `later`.
3. Run the script and export the table to a private folder:
   ```
   python recommender.py --marks private/marks.csv --modules private/modules.csv --export private/docs
   ```
4. Copy `docs/index.html` into `private/docs/` to use the page with your table.

Never commit real marks. The exported table holds rates only, and leaves out links resting on fewer than five students. Check with your data protection lead before publishing a table built from real marks.

## Files

| File | Purpose |
|---|---|
| `recommender.py` | Table, scoring, export and command line |
| `make_example_data.py` | Writes the made-up example data (seeded) |
| `example/` | Made-up marks and modules |
| `docs/index.html` | Student-facing page |
| `docs/table.js` | Exported table for the example data (both rules) |
| `template/` | Blank headers for your own data |
| `tests/` | Unit tests and the expected scores for one example student |

## Citing

A paper describing the method is in preparation.
