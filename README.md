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

## Step by step

You need Python 3 and a web browser. There is nothing else to install.

### A. Try the example

1. Download this repository (the green **Code** button, then **Download ZIP**) and unzip it.
2. Open the `docs` folder and double-click `index.html`. It opens in your browser.
3. Press **Try an example**, or type some marks into the boxes. The list on the right builds as you type.

That is the whole student side. To see the same thing from the command line, open a terminal in the repository folder and run:

```
python recommender.py --marks example/marks.csv --modules example/modules.csv --student "M101=72,M102=55,M103=64,M104=70,M201=58,M202=75,M203=61,M204=66"
```

### B. Use your own marks (staff)

1. Make a folder named `private` inside the repository folder. Git is set to ignore it, so nothing in it can be committed by accident.
2. Copy the two files from `template` into `private` and rename them `marks.csv` and `modules.csv`.
3. Fill in `modules.csv`, one line per module: its code, its title, and `early` or `later`.

   ```
   code,title,stage
   EE101,Circuits,early
   EE301,Control Systems,later
   ```

4. Fill in `marks.csv`, one line per past student. The first column is any label for the row. Then there is one column per module code, in any order. Leave a cell empty where the student did not take the module.

   ```
   student,EE101,EE102,EE301
   s1,72,55,68
   s2,61,,74
   ```

5. Build the table:

   ```
   python recommender.py --marks private/marks.csv --modules private/modules.csv --export private/docs
   ```

   This writes `private/docs/table.js`. It holds percentages only, for both rules.
6. Copy `docs/index.html` into `private/docs`, so the page and its table sit side by side.
7. Double-click `private/docs/index.html` and try a few marks to check the list looks sensible.

### C. Give the page to students

1. Put the two files from `private/docs` (`index.html` and `table.js`) together on a web space your students can reach, such as a department site or intranet page.
2. Send students the link. They type in their marks and read their list.

Check with your data protection lead before publishing a table built from real marks. Never commit real marks to a repository.

### D. Update it for a new year

Add the new students to `private/marks.csv`, run the command in B5 again, and replace `table.js` on the web space. The page itself does not change.

## Options

| Option | What it does | Default |
|---|---|---|
| `--marks`, `--modules` | The two input files | required |
| `--rule threshold` | "Did well" means a mark at or above the threshold | this one |
| `--rule own_average` | "Did well" means a mark above the student's own average | |
| `--threshold` | The mark for the threshold rule | 70 |
| `--min-support` | Leave out any figure that rests on fewer past students than this | 5 |
| `--student` | Print the list for one student, for example `"EE101=72,EE102=55"` | |
| `--export DIR` | Write `DIR/table.js` for the web page | |

On the web page a student can switch between the two rules.

## Files

| File | Purpose |
|---|---|
| `recommender.py` | Builds the table, scores a student, writes the table for the web page |
| `docs/index.html` | The page students use |
| `docs/table.js` | The table for the made-up example |
| `example/` | Made-up marks and modules |
| `template/` | Blank files to start your own |
| `make_example_data.py` | Makes the example marks again (same result every time) |
| `tests/` | Unit tests, and the expected scores for one example student |

To run the tests:

```
python -m unittest discover -s tests
```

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

## Citing

A paper describing the method is in preparation.
