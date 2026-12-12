# DomainPack reference

`load_domain_pack(source)` validates a JSON path, `Path`, or dictionary and returns `DomainPackConfig`. The required top-level sections are:

| Section | Shape and purpose |
| --- | --- |
| `map` | Object with positive integer `width` and `height`, plus object `places`. |
| `activities` | Non-empty array; each item is a non-empty string or an object with a non-empty string `key`. |
| `values` | Object for numeric tuning such as non-negative `decision_minutes` and `shop_price`. |
| `economy` | Object containing object `items` and object `recipes`. |
| `copy` | Object whose keys and values are strings for domain text. |

Validation raises `DomainPackError` with a field path such as `map.width`, `activities[0]`, or `economy.items`. Keep policy, text, and tuning here rather than in fixed harness operations.

Common mistakes: omit a required section, use boolean values where numbers are expected, use zero/negative map dimensions, pass an empty activities array, or put non-string copy values in the pack. Start from `examples/town/domain_pack.json` and extend it deliberately.
