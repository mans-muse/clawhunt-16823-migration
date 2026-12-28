# API v2 spec (extract)

## Coordinates
v2 stores WGS-84. Legacy GCJ-02 uses the standard offset transform
(constants a=6378245.0, ee=0.00669342162296594323; bounding box
lat 0.8293..55.8271, lng 72.004..137.8347; outside the box coordinates
are unchanged). The forward transform WGS-84 -> GCJ-02 is the usual
trigonometric offset; the inverse is obtained by fixed-point iteration
until the correction is < 1e-9 degrees. Any implementation meeting
the roundtrip tolerance (< 1e-6) is acceptable.

## Error codes
INVALID_PAGINATION, STATION_NOT_FOUND, TRIP_NOT_FOUND, TRIP_CANCELLED,
INVALID_SEATS, SOLD_OUT, BOOKING_NOT_FOUND. Errors are raised as
`app.errors.ApiError` with `.code` set to one of these strings.

## Pagination
1-based `page`; `page_size` between 1 and 100. Responses carry
`items`, `total`, `page`, `page_size`. Ordering must be stable.

## Idempotency
Booking creation and trip migration are keyed by `idempotency_key`;
replaying the same key returns the original record and creates no
duplicate.
