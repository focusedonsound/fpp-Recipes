<?php

# $menuEntries is an array of menu entries for this plugin - see
# fpp-plugin-Template/menu.inc. At most ONE entry per type
# (status/content/output/help). Recipes is primarily a build-and-manage page
# (the recipe gallery + editor), so it lives under 'content' (Content Setup).

$menuEntries = Array(
	Array(
		'text' => 'Recipes',
		'type' => 'content',
		'page' => 'www/index.php',
		'wrap' => 1
	)
);

foreach ($menuEntries as $entry)
{
	if ($entry['type'] != $menu)
		continue;

	if (preg_match('/^http.?:\/\//', $entry['page']))
	{
		printf("<li><a href='%s' target='_blank'>%s</a></li>\n",
			$entry['page'], $entry['text']);
	}
	else
	{
		$nopage = '';
		if (isset($entry['wrap']) && ($entry['wrap'] == 0))
			$nopage = '&nopage=1';

		printf("<li><a href='plugin.php?plugin=%s&page=%s%s'>%s</a></li>\n",
			$plugin, $entry['page'], $nopage, $entry['text']);
	}
}
?>
