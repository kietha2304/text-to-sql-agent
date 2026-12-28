{# Drops the views that are no longer in the project, so removing a model really hides its table. #}
{% macro drop_removed_views() %}
  {% if execute and flags.WHICH in ["run", "build"] %}
    {% set wanted = [] %}
    {% for node in graph.nodes.values() if node.resource_type == "model" %}
      {% do wanted.append(node.alias) %}
    {% endfor %}
    {% set views = "internal_mcp_writer." ~ target.schema %}
    {% for row in run_query("SHOW VIEWS IN " ~ views).rows if row["viewName"] not in wanted %}
      {% do log("Dropping view " ~ row["viewName"] ~ ", which is no longer in the project", info=true) %}
      {% do run_query("DROP VIEW " ~ views ~ ".`" ~ row["viewName"] ~ "`") %}
    {% endfor %}
  {% endif %}
{% endmacro %}
