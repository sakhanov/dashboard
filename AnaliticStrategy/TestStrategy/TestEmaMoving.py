#Подключи библиотеку MOEX и технического анализа pandas

print("Testing Gradient Optimization")

from moexalgo import session
from moexalgo import Ticker
from ta.trend import EMAIndicator
import ta
import matplotlib.pyplot  as plt
import os
import moexalgo

Period = 50

username = os.getenv("MOEXALGO_USERNAME")
password = os.getenv("MOEXALGO_PASSWORD")

session.authorize(username, password)

# Прочитай значение индекса московской биржи по дневным свечкам:



tiker = Ticker('IMOEX')

# получим дневные свечи с 2020 года
df = tiker.candles(start='2022-04-01',end='2027-12-30',period= moexalgo.CandlePeriod.ONE_DAY)

df["ht"] = df.close.pct_change()

PeriodTetsTrand = 1

# Расчитай экспотенциально скользящие средние и добавить их в массив df
# поле ma период Period библиотека ta:
view =True
for iPeriod in range(2, 300):
    df["ma"] = EMAIndicator(df.ht, iPeriod).ema_indicator()
    df["ma"] = (df.close/df.close.shift(iPeriod) - 1)/iPeriod;
    df["ht"] = (df.close/df.close.shift(1) - 1)/1;

    df["ma1"] = df["ma"].shift(PeriodTetsTrand)
    df["q"] = df.apply(lambda x: 1 if x.ma > x.ht else -1, axis=1)
    df["close1"] = df["close"].shift(1)

    df['profit'] = (df.close.shift(1) - df.close) * df.q

    profit = df.profit.sum()
    print(iPeriod, profit)
    if view:
        print(df[["ma", "ht", "close", "close1", "q", "profit"]].tail(20))

        df['totalProfit'] = df.profit.cumsum()
        df.totalProfit.plot()
        plt.show()
        break



