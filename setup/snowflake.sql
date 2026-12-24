-- One-time Snowflake setup. Run in a Snowsight worksheet as ACCOUNTADMIN.
-- Contains no secrets. Fill in <YOUR_USER> and <PUBLIC_KEY> in the worksheet, not in this file.

use role accountadmin;

-- Hard spending limit for this project: at 100% the warehouse stops, even mid-query.
create resource monitor if not exists k12_monitor
    with credit_quota = 5
    triggers on 75 percent do notify
             on 100 percent do suspend_immediate;

-- The smallest size. It sleeps after 60 idle seconds and starts only when a query needs it.
create warehouse if not exists k12_wh
    warehouse_size = 'XSMALL'
    auto_suspend = 60
    auto_resume = true
    initially_suspended = true;
alter warehouse k12_wh set resource_monitor = k12_monitor;

create database if not exists k12;

-- The loader and dbt use this role. It is granted only this warehouse and database.
create role if not exists k12_transformer;
grant usage on warehouse k12_wh to role k12_transformer;
grant usage, create schema on database k12 to role k12_transformer;
grant role k12_transformer to user <YOUR_USER>;

-- The public half of the key pair. The private half stays on your computer.
alter user <YOUR_USER> set rsa_public_key = '<PUBLIC_KEY>';

-- The value for SNOWFLAKE_ACCOUNT in .env.
select current_organization_name() || '-' || current_account_name() as snowflake_account;
