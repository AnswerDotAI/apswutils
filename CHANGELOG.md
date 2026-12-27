# Release notes

<!-- do not remove -->

## 0.1.9

### Bug Fixes

- Respect the APSW connection's variable limit when batching inserts ([#36](https://github.com/AnswerDotAI/apswutils/pull/36)), thanks to [@jph00](https://github.com/jph00)


## 0.1.8

### Bug Fixes

- Preserve triggers when adding nullable foreign keys ([#35](https://github.com/AnswerDotAI/apswutils/pull/35)), thanks to [@jph00](https://github.com/jph00)


## 0.1.7

### Bug Fixes

- Preserve ownership checks when retrying scoped writes ([#34](https://github.com/AnswerDotAI/apswutils/pull/34)), thanks to [@jph00](https://github.com/jph00)


## 0.1.6

### Bug Fixes

- Share SQLite implementation and fix scoped writes ([#33](https://github.com/AnswerDotAI/apswutils/pull/33)), thanks to [@jph00](https://github.com/jph00)


## 0.1.5

### Bug Fixes

- Preserve SQLite defaults in mixed batches and generated keys during schema changes ([#32](https://github.com/AnswerDotAI/apswutils/pull/32)), thanks to [@jph00](https://github.com/jph00)


## 0.1.4

### Bug Fixes

- Preserve schema defaults and return the correct rows after upserts ([#31](https://github.com/AnswerDotAI/apswutils/pull/31)), thanks to [@jph00](https://github.com/jph00)


## 0.1.3

### New Features

- Support scoped SQLite upserts ([#30](https://github.com/AnswerDotAI/apswutils/pull/30)), thanks to [@jph00](https://github.com/jph00)

## 0.1.2

- Fix SQLExpr repr

## 0.1.1

- Query fix to accept dict as parameters bug
- Allow using SQL functions for default values
- Use rowtrace func to convert row to dict
- Database.query() rows as AttrDict via AttrDictRowFactory
- Remove OperationError

## 0.1.0

- Bump version number due to breaking change

## 0.0.3

### Breaking changes

- `fetchone` has been renamed to `item`, and now raises an exception if >1 rows or fields are present

## 0.0.2

### New features

- Add `modify_table_schema`
- Custom logging


## 0.0.1

Initial release.
