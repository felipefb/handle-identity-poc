# Exercise identifier format

This invented format is used only for this exercise. It is not a national or real tax identifier.

There are nine characters, with no separators: two uppercase letters, six digits and one check character.

- Person: the first letter of each of the two surnames, followed by birth date as `YYMMDD`. Use `X` as the second letter for one surname.
- Organization: the first two letters of its registered name, followed by incorporation date as `YYMMDD`. For organizations the exported `birth_date` field holds that incorporation date.
- For the first eight characters, map `0`–`9` to 0–9 and `A`–`Z` to 10–35. Multiply them, in order, by `9, 8, 7, 6, 5, 4, 3, 2`; sum; take modulo 36; map back through the same alphabet to get the check character.

The check character detects some transcription errors. It does not establish who supplied an identifier or who owns it. Accents do not change the letter mapping. Ignore surname particles (`de`, `del`, `la`, `da`, `do`, `dos`, `das`) when taking initials; for example, de la Cruz Ortega gives `CO`. A missing birth date leaves the letter fit check available, but does not provide a date to compare.
