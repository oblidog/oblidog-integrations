# Changelog

All notable changes to this project are documented in this file.

## v0.6.0 (2027-01-02)

### Feat

- **integrations**: propose category schema updates on demand (#77)

## v0.5.1 (2027-01-02)

### Fix

- **deps**: update Oblidog SDK to 0.4.1 (#75)

## v0.5.0 (2026-12-28)

### Feat

- **integrations**: register category schemas during explicit setup (#72)

## v0.4.11 (2026-12-24)

### Fix

- **deps**: bump the python-dependencies group with 4 updates (#69)

## v0.4.10 (2026-12-04)

### Fix

- **deps**: release soupsieve security update (#65)

## v0.4.9 (2026-12-02)

### Fix

- **deps**: bump the python-dependencies group with 4 updates (#63)

## v0.4.8 (2026-11-08)

### Fix

- sync e-Kartoteka obligations without fee-period details (#58)

## v0.4.7 (2026-10-23)

### Fix

- **deps**: bump certifi from 2026.7.22 to 2026.10.19 (#52)

## v0.4.6 (2026-10-08)

### Fix

- handle sparse interest ledgers and flag changed settlement amounts (#47)

## v0.4.5 (2026-10-06)

### Fix

- **logging**: unify scheduler logs and confirm Ledger run startup (#43)
- **integrations**: retry transient provider failures with backoff (#38)
- **iprzedszkole**: reject stale periods and handle late charge detection (#41)
- **iprzedszkole**: populate pending obligations from receivables (#36)

## v0.4.4 (2026-09-27)

### Fix

- **iprzedszkole**: preserve components when fees disappear (#34)

## v0.4.3 (2026-09-18)

### Fix

- use component mutation results (#31)

## v0.4.2 (2026-09-12)

### Fix

- migrate integrations to oblidog client 0.1.2 (#29)

## v0.4.1 (2026-09-11)

### Refactor

- use integration category context (#26)

## v0.4.0 (2026-09-09)

### Feat

- report integration health around runner execution (#24)

## v0.3.0 (2026-09-07)

### Feat

- add iPrzedszkole integration (#21)

## v0.2.0 (2026-09-07)

### Feat

- **nju**: export account summary category data (#19)

## v0.1.1 (2026-09-06)

### Refactor

- **deploy**: use host cron with one-shot containers (#16)

## v0.1.0 (2026-09-06)

### Feat

- **nju**: add mobile invoice integration (#15)
- **deploy**: add integration scheduler (#14)
- **deploy**: containerize integrations and add release pipeline (#12)
- **ekartoteka**: add integration and obligation import support (#4)

### Refactor

- **sdk**: migrate to oblidog client (#13)
