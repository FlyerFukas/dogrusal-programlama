# dogrusal-programlama

<p align="center">
  <img src=".github/kapak.gif" alt="Feasible region for tables and chairs; the profit line stops at 80 tables and 30 chairs, profit 4,100" width="100%">
</p>

<p align="center"><b>Turn limited hours, budget or stock into the plan that earns the most, and see what one more unit of each resource is worth.</b></p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-PolyForm%20Noncommercial-0b2545" alt="license: PolyForm Noncommercial"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.10%2B-3776AB" alt="Python: 3.10%2B"></a>
  <a href="testler"><img src="https://img.shields.io/badge/tests-207%20passing-2e7d32" alt="tests: 207 passing"></a>
</p>

<p align="center">
  <a href="#try-it">Try it</a> · <a href="#what-you-get">What you get</a> · <a href="#why-trust-it">Why trust it</a> · <a href="README.tr.md">Türkçe</a>
</p>


Write the problem the way you would say it. The library finds the best plan, shows which resource is the bottleneck, and tells you how far each number can move before the plan changes.

## The example above

A workshop makes tables (40 profit each) and chairs (30 each). A table needs 3 hours of carpentry and a chair 2; there are 300 hours. Painting allows 110 pieces in total.

```python
from dogrusalprog import DPModeli, coz, duyarlilik

m = DPModeli.metinden("enb: 40 masa + 30 sandalye; marangoz: 3 masa + 2 sandalye <= 300; boya: masa + sandalye <= 110")
print(coz(m).sonuc.yorum)
print(duyarlilik(m).metin())
```

```
En iyi Z = 4100; çözüm: masa = 80, sandalye = 30; darboğaz (bağlayıcı) kısıtlar: marangoz, boya;
en değerli kaynak 'marangoz': bir birimi Z'yi +10 değiştirir.
```

Best plan: 80 tables and 30 chairs, profit 4,100. Both carpentry and painting are fully used, and one extra carpentry hour adds 10. Making only tables would earn 4,000. (`enb` means maximise, `masa` is table, `sandalye` is chair.)

## Try it

```bash
pip install "dogrusal-programlama @ git+https://github.com/FlyerFukas/dogrusal-programlama"
dogrusalprog model.txt --duyarlilik     # the same from the command line
```

## What you get

- **Best plan** with the HiGHS solver, for whole numbers too (staff shifts, machines).
- **Shadow prices:** what one more hour, kilo or lira of each resource is worth.
- **Ranges:** how far a price or a limit can move before the plan changes.
- **Every step on screen:** simplex tables in exact fractions, Big M, two-phase and dual simplex. Useful for teaching and for checking by hand.
- **Game theory:** the best mixed strategy in a two-player game.
- **Excel:** writes the model as a Solver sheet with formulas, for colleagues who work in Excel.

## Why trust it

207 automated checks. Every answer is compared with SciPy's HiGHS solver, and random models are also solved with PuLP and CBC. Worked examples are recomputed in exact fractions.

Related: [zaman-serileri](https://github.com/FlyerFukas/zaman-serileri) to forecast the demand you are planning for.

## Licence

Source-available. Free for personal use, study and research under [PolyForm Noncommercial 1.0.0](LICENSE). Commercial use needs a licence: see [COMMERCIAL.md](COMMERCIAL.md).
