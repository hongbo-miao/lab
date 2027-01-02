-- List extensions
select * from pg_available_extensions;  -- noqa: AM04

-- Install extension
create extension if not exists pg_graphql;
