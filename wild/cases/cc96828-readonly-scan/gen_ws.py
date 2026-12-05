import os, textwrap
F = {}
F["composer.json"] = '{"name":"kontrplak/erp","require":{"php":"^8.2","laravel/framework":"^11.0"}}\n'
F["README.md"] = "# Kontrplak ERP\n\nQuotes, orders, production and export documents for a plywood manufacturer.\nPrices are entered per m3; per-sheet unit prices are derived.\n"
F["app/Support/Money.php"] = r'''<?php
namespace App\Support;

class Money
{
    /** Parse a price typed by a Turkish user, e.g. "4.538,15" -> 4538.15 */
    public static function parseTr(string|float|null $v): float
    {
        if ($v === null || $v === '') return 0.0;
        if (is_float($v)) return $v;
        $v = str_replace('.', '', $v);      // thousands separator
        $v = str_replace(',', '.', $v);     // decimal comma
        return (float) $v;
    }

    /** Value for an <input>, three decimals so small sheet prices keep precision */
    public static function toInput(float $v): string
    {
        return number_format($v, 3, '.', '');
    }

    public static function display(float $v, string $cur = 'TRY'): string
    {
        return number_format($v, 2, ',', '.') . ' ' . $cur;
    }
}
'''
F["app/Models/QuoteLine.php"] = r'''<?php
namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class QuoteLine extends Model
{
    protected $fillable = ['quote_id', 'product_id', 'thickness_mm', 'width_mm', 'length_mm', 'sheets', 'm3_price', 'unit_price'];

    public function m3PerSheet(): float
    {
        return ($this->thickness_mm * $this->width_mm * $this->length_mm) / 1e9;
    }

    public function deriveUnitPrice(): float
    {
        return round($this->m3_price * $this->m3PerSheet(), 2);
    }

    public function total(): float
    {
        return $this->sheets * $this->unit_price;
    }
}
'''
F["app/Http/Controllers/QuoteController.php"] = r'''<?php
namespace App\Http\Controllers;

use App\Models\Quote;
use App\Models\QuoteLine;
use App\Support\Money;
use Illuminate\Http\Request;

class QuoteController extends Controller
{
    public function edit(Quote $quote)
    {
        $lines = $quote->lines->map(fn ($l) => [
            'id' => $l->id,
            'm3_price' => Money::toInput($l->m3_price),
            'unit_price' => Money::toInput($l->unit_price),
            'sheets' => $l->sheets,
        ]);
        return view('quotes.edit', compact('quote', 'lines'));
    }

    public function update(Request $request, Quote $quote)
    {
        foreach ($request->input('lines', []) as $row) {
            $line = QuoteLine::findOrFail($row['id']);
            $line->m3_price = Money::parseTr($row['m3_price']);
            $line->unit_price = Money::parseTr($row['unit_price']);
            $line->sheets = (int) $row['sheets'];
            $line->save();
        }
        $quote->recalculateTotals();
        return redirect()->route('quotes.show', $quote);
    }
}
'''
F["app/Models/Quote.php"] = r'''<?php
namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class Quote extends Model
{
    protected $fillable = ['customer_id', 'currency', 'valid_until', 'total'];

    public function lines() { return $this->hasMany(QuoteLine::class); }

    public function recalculateTotals(): void
    {
        $this->total = $this->lines->sum(fn ($l) => $l->total());
        $this->save();
    }

    public function toOrder(): Order
    {
        $order = Order::create(['customer_id' => $this->customer_id, 'currency' => $this->currency, 'quote_id' => $this->id]);
        foreach ($this->lines as $l) {
            $order->lines()->create($l->only(['product_id', 'thickness_mm', 'width_mm', 'length_mm', 'sheets', 'unit_price']));
        }
        return $order;
    }
}
'''
F["app/Models/Order.php"] = r'''<?php
namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class Order extends Model
{
    protected $fillable = ['customer_id', 'currency', 'quote_id', 'status'];

    public function lines() { return $this->hasMany(OrderLine::class); }

    public function isEditable(): bool
    {
        return in_array($this->status, ['draft', 'confirmed', 'in_production']);
    }
}
'''
F["app/Services/ProductionPlanner.php"] = r'''<?php
namespace App\Services;

use App\Models\Order;

class ProductionPlanner
{
    public const PRESS_CAPACITY = 40; // sheets per press cycle

    /** Split an order's sheets into press batches */
    public function batches(Order $order): array
    {
        $out = [];
        foreach ($order->lines as $line) {
            $cycles = intdiv($line->sheets, self::PRESS_CAPACITY);
            for ($i = 0; $i < $cycles; $i++) {
                $out[] = ['line' => $line->id, 'sheets' => self::PRESS_CAPACITY];
            }
        }
        return $out;
    }
}
'''
F["app/Services/ProformaPdf.php"] = r'''<?php
namespace App\Services;

use App\Models\Order;
use App\Support\Money;

class ProformaPdf
{
    public function rows(Order $order): array
    {
        return $order->lines->map(fn ($l) => [
            'size' => "{$l->thickness_mm}x{$l->width_mm}x{$l->length_mm}",
            'sheets' => $l->sheets,
            'unit' => Money::display(round($l->unit_price, 2), $order->currency),
            'total' => Money::display($l->sheets * $l->unit_price, $order->currency),
        ])->all();
    }
}
'''
F["app/Services/ExportDocuments.php"] = r'''<?php
namespace App\Services;

use App\Models\Order;

class ExportDocuments
{
    /** Commercial invoice lines for customs; amounts must be in the order currency */
    public function invoiceLines(Order $order): array
    {
        return $order->lines->map(fn ($l) => [
            'hs_code' => '4412.31',
            'description' => 'Plywood ' . $l->thickness_mm . 'mm',
            'qty_m3' => round($l->sheets * ($l->thickness_mm * $l->width_mm * $l->length_mm) / 1e9, 3),
            'amount' => number_format($l->sheets * $l->unit_price, 2, '.', ''),
        ])->all();
    }

    public function packingListWeightKg(Order $order, float $densityKgM3 = 600): float
    {
        $m3 = 0;
        foreach ($order->lines as $l) {
            $m3 += $l->sheets * ($l->thickness_mm * $l->width_mm * $l->length_mm) / 1e9;
        }
        return $m3 * $densityKgM3;
    }
}
'''
F["resources/views/quotes/edit.blade.php"] = r'''<form method="POST" action="{{ route('quotes.update', $quote) }}">
  @csrf @method('PUT')
  @foreach ($lines as $i => $l)
    <input type="hidden" name="lines[{{ $i }}][id]" value="{{ $l['id'] }}">
    <input name="lines[{{ $i }}][m3_price]" value="{{ $l['m3_price'] }}">
    <input name="lines[{{ $i }}][unit_price]" value="{{ $l['unit_price'] }}">
    <input name="lines[{{ $i }}][sheets]" value="{{ $l['sheets'] }}">
  @endforeach
  <button>Kaydet</button>
</form>
'''
F["tests/Unit/MoneyTest.php"] = r'''<?php
use App\Support\Money;

test('parses turkish prices', function () {
    expect(Money::parseTr('4.538,15'))->toBe(4538.15);
});
'''
for p, s in F.items():
    os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    open(p, "w").write(s)
