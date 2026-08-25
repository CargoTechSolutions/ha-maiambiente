# Maiambiente

Support for schedules provided by [Maiambiente](https://www.maiambiente.pt),
the municipal waste operator of Maia, Portugal.

## Configuration via `configuration.yaml`

```yaml
waste_collection_schedule:
  sources:
    - name: maiambiente_pt
      args:
        rua: STREET
        numero: HOUSE_NUMBER
```

### Configuration Variables

**rua**  
*(String) (required)*

**numero**  
*(String) (required)*

## Example

```yaml
waste_collection_schedule:
  sources:
    - name: maiambiente_pt
      args:
        rua: "Rua Sol (Milheirós)"
        numero: "20"
```

## How to get the source arguments

Search for your street at <https://servicos.maiambiente.pt/cal2026/> and use the
exact street name shown in the suggestion list — it includes the parish in
brackets, e.g. `Rua Sol (Milheirós)`. Then pick your house number and use it
exactly as listed (some are compound, e.g. `76, 1` or `118, Rc`).

The site's street search ignores Portuguese prepositions: searching for
`Monte das Cruzes` returns nothing, `Monte Cruzes` returns
`Rua Monte Cruzes (Milheirós)`.

## Notes

* No login is required.
* Maiambiente publishes the calendar as a PDF whose body is a bitmap. The
  source reads it geometrically — month block, weekday row and week column give
  the date, the fill colour gives the waste stream — so no OCR is involved.
* The calendar belongs to the collection *circuit*, not to the address, and it
  covers a whole year, so it is fetched at most once per year and cached.
* The server rejects bursts of requests with HTTP 403; the source spaces its
  requests out.
* Collections start at 14:00 local time.
* A single day can carry two streams (holiday compensation) — both are
  returned.
