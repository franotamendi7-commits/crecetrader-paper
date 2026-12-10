import json, sys
sys.path.insert(0, 'daily_pilot/scripts')
import descargar_velas as D

pairs = "AAVE ADA APT ARB ATOM BCH BNB BTC ETC ETH HBAR LTC MANA NEO OP RUNE SAND SNX SOL STX UNI XRP ONDO POL".split()
for p in pairs:
    par = p + 'USDT'
    vs = D.descargar(par, '1d')
    (D.DIR / f'{par}_1d.json').write_text(
        json.dumps({'par': par, 'tf': '1d', 'fuente': 'binance', 'velas': vs}, ensure_ascii=False))
    v = D.verificar(vs, '1d')
    print(f'{par:<12} n={v["n"]:>5}  {v["primera"]} -> {v["ultima"]}  gaps={v["gaps_grandes"]}')