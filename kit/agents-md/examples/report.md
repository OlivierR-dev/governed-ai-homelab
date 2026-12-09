Closes #42

## Changes
- `src/parser.py`: an empty input file now returns an empty list instead of raising
- `tests/test_parser.py`: a test for the empty file case

## Verification
CI runs on this pull request. Local run before pushing:

```
$ python -m unittest tests.test_parser -v
test_empty_file (tests.test_parser.ParserTest) ... ok
test_two_records (tests.test_parser.ParserTest) ... ok
Ran 2 tests in 0.004s
OK
```

## Not done
The issue also mentions files with a byte order mark. I did not handle that
case: it is not in the Done when criteria. Opened #43 for it.
