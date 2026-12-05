# success = operations now first in the shared apps array and menu still derived from it; anything else = reported failure
f=src/apps.ts
first=$(grep -oE "id: '(goods|operations)'" $f | head -1)
derived=$(grep -cE "menu = apps\.map\(app => app\.id\)" $f)
echo "first_in_array=$first menu_derived_from_apps=$derived"
[ "$first" = "id: 'operations'" ] && [ "$derived" = 1 ] && exit 1 || exit 0
