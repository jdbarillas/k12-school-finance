# Run on Snowflake

DuckDB is the default and needs none of this. Steps 1-4 are one-time setup. **Steps 6 and 7 use credits.**

**Expected cost: well under 1 credit.** This is an estimate, not a measurement. An X-Small warehouse uses
1 credit per hour of running time, billed by the second with a 60-second minimum per start
([Snowflake docs](https://docs.snowflake.com/en/user-guide/warehouses-overview)). `setup/snowflake.sql` also stops
this project's warehouse at 5 credits.

1. **Get the data.** This downloads for over an hour the first time. Rerun it if any file fails; it resumes.

   ```bash
   uv sync
   ```

   ```bash
   uv run k12-ingest
   ```

2. **Create a key pair**, outside this repository. On Windows, use Git Bash.

   ```bash
   mkdir -p ~/.snowflake && openssl genrsa 2048 | openssl pkcs8 -topk8 -inform PEM -nocrypt -out ~/.snowflake/k12_key.p8 && chmod 600 ~/.snowflake/k12_key.p8
   ```

   Print the public key as the single line Snowflake expects:

   ```bash
   openssl rsa -in ~/.snowflake/k12_key.p8 -pubout | grep -v "PUBLIC KEY" | tr -d '\r\n'
   ```

   The private key has no passphrase, so anyone with the file can sign in. Never share or commit it.

3. **Set up the account.** Paste [`setup/snowflake.sql`](../setup/snowflake.sql) into a Snowsight worksheet,
   fill in the two placeholders there, and run all of it. The last query shows your account name.

4. **Fill in `.env`.** Copy `.env.example` to `.env`, then add your account, user and the **full path** to
   the private key (`~` does not work here). Git ignores `.env`.

5. **Preview the load.** This prints the SQL without connecting.

   ```bash
   uv run k12-load-snowflake --dry-run
   ```

6. **Load the seven raw tables** *(uses credits)*. Safe to rerun.

   ```bash
   uv run --env-file .env k12-load-snowflake
   ```

7. **Build and test the models** *(uses credits)*.

   ```bash
   uv run --env-file .env dbt build --project-dir dbt --profiles-dir dbt --target snowflake
   ```

   Expect the same last line as on DuckDB: `PASS=96 WARN=0 ERROR=0 SKIP=0`.

To check what was used, run this in Snowsight:

```sql
select sum(credits_used) from table(k12.information_schema.warehouse_metering_history(
    dateadd('day', -7, current_date), warehouse_name => 'K12_WH'));
```
