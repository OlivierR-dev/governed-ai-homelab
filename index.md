---
layout: page
title: Articles
---

{% assign fr = site.pages | where_exp: "p", "p.path contains 'articles/fr/'" | sort: "path" %}
{% assign en = site.pages | where_exp: "p", "p.path contains 'articles/en/'" | sort: "path" %}

{% if fr.size > 0 %}
## En français

{% for p in fr %}- [{{ p.title }}]({{ p.url | relative_url }})
{% endfor %}
{% endif %}

{% if en.size > 0 %}
## In English

{% for p in en %}- [{{ p.title }}]({{ p.url | relative_url }})
{% endfor %}
{% endif %}

{% if fr.size == 0 and en.size == 0 %}
Nothing published yet.
{% endif %}

The reusable patterns these articles refer to are in the repository: [github.com/OlivierR-dev/governed-ai-homelab](https://github.com/OlivierR-dev/governed-ai-homelab).
