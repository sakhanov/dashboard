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


# Расчитай экспотенциально скользящие средние и добавить их в массив df
# поле ma период Period библиотека ta:
for iPeriod in range(Period, Period+1):
    df["ma"] = EMAIndicator(df.ht, iPeriod).ema_indicator()
    df.fillna(0, inplace=True)
    df['q'] = 0.
    q0 = 0
    deltaL = 1000
    for i in range(len(df)):

        try:
            q = q0 + df.ma[i] * deltaL / df.close[i]
            q0 = q
            df.at[i, 'q'] = q0

        except:
            print(i)
    df['profit'] = (df.close.shift(1) - df.close) * df.q

    profit = df.profit.sum()
    print(iPeriod, profit)
    df['totalProfit'] = df.profit.cumsum()
    df.totalProfit.plot()
    plt.show()



