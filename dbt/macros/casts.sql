{# Raw columns are text. Some whole numbers arrive as "123.0", so go through a decimal first. #}
{% macro to_integer(column) -%}
    cast(cast({{ column }} as decimal(18, 2)) as bigint)
{%- endmacro %}

{# Census publishes thousands of dollars. Convert once, here, so every model uses whole dollars. #}
{% macro thousands_to_dollars(column) -%}
    {{ to_integer(column) }} * 1000
{%- endmacro %}

{# Urban codes: -1 missing, -2 not applicable, -3 suppressed. None of them is a quantity. #}
{% macro urban_count(column) -%}
    case when {{ to_integer(column) }} >= 0 then {{ to_integer(column) }} end
{%- endmacro %}
