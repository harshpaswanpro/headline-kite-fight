-- One line per version shown. "raw" is the archive file, read by source.py.
create or replace table shown as
select clickability_test_id as test, headline, coalesce(eyecatcher_id, '') as picture, coalesce(excerpt, '') as excerpt, coalesce(lede, '') as lede,
       impressions::int as views, clicks::int as clicks, created_at::timestamp as made,
       row_number() over (order by clickability_test_id, created_at, headline, eyecatcher_id, excerpt, lede, impressions, clicks) as id
from raw;

create or replace table tests as
select test, min(made) as made, count(*) as versions, sum(views) as views from shown group by test;

-- Same test, same picture: any difference comes from the words. Repeated versions of a headline are added together.
create or replace view messages as
select test, picture, headline, sum(shown.views)::int as views, sum(clicks)::int as clicks, min(t.made) as made
from shown join tests t using (test) join kept using (test)
group by test, picture, headline
qualify count(*) over (partition by test, picture) > 1;

-- Pairs of versions a reader could not tell apart.
create or replace view twins as
select a.test, a.views as views_a, a.clicks as clicks_a, b.views as views_b, b.clicks as clicks_b
from shown a join shown b on a.test = b.test and a.id < b.id and a.headline = b.headline and a.picture = b.picture and a.excerpt = b.excerpt and a.lede = b.lede
join kept on kept.test = a.test
order by a.test, a.id, b.id;
