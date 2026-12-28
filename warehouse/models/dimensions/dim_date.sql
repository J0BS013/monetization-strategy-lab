select d::date date, date_trunc('week',d)::date week_start,
       date_trunc('month',d)::date month_start,
       date_trunc('month',d)::date >= date '{{ var("coverage_start") }}'
       and last_day(d) <= least(date '{{ var("coverage_end") }}',date '{{ var("as_of") }}') complete_month
from generate_series(date '{{ var("coverage_start") }}',
 least(date '{{ var("coverage_end") }}',date '{{ var("as_of") }}'),interval 1 day) t(d)
