# Own measurements on project data, 2026-12-15 (machine output)

Universe: currently listed NASDAQ stocks (survivorship bias), annualised 63-day volatility >= 80%, median daily turnover >= 1M USD. Buy next open, limit sell +10%, exit at close of day 126; net of 0.45%/min 7 USD fees at 2000 USD. 'lost>30%' = target missed and down more than 30% at exit. 1998-2012 prices were never used before in development, so they are an independent check of the VIX >= 24.5 signal. Episode = signal days less than 30 calendar days apart. Confidence intervals resample whole episodes. Fundamental filter = drop weakest 30% by project score; only available from 2013.

## A. Exit rules, 2013-2026, with fundamental filter (net per trade; columns 13-20/21-26, all days / VIX signal days; vs = change against 126-day +10% rule)
```
13-20 sig 28930 23
13-20 all 40858 97
21-26 sig 14714 29
21-26 all 83512 66
                    net                                      vs                                  lost30                                    days                              
set           13-20 all 13-20 sig 21-26 all 21-26 sig 13-20 all 13-20 sig 21-26 all 21-26 sig 13-20 all 13-20 sig 21-26 all 21-26 sig 13-20 all 13-20 sig 21-26 all 21-26 sig
rule                                                                                                                                                                         
hold252          0.0688    0.0840    0.0086    0.0298    0.0050    0.0077    0.0022    0.0036    0.0287    0.0071    0.1102    0.0859   34.1743   27.5299   56.2553   43.6010
hold189          0.0676    0.0826    0.0091    0.0317    0.0038    0.0063    0.0027    0.0055    0.0283    0.0066    0.1120    0.0825   31.1980   26.1885   47.4869   36.9172
base             0.0638    0.0763    0.0086    0.0314    0.0000    0.0000    0.0000    0.0000    0.0277    0.0091    0.1115    0.0845   27.2086   23.7614   36.4192   28.0869
after63->+5%     0.0624    0.0747    0.0093    0.0326   -0.0014   -0.0016    0.0008    0.0012    0.0268    0.0088    0.1087    0.0817   26.4346   23.0454   35.6414   27.4876
after63->+3%     0.0614    0.0738    0.0092    0.0327   -0.0024   -0.0025    0.0007    0.0013    0.0265    0.0086    0.1073    0.0807   26.0997   22.6893   35.3134   27.2317
after42->+5%     0.0613    0.0736    0.0096    0.0333   -0.0025   -0.0027    0.0010    0.0019    0.0259    0.0085    0.1060    0.0787   25.5357   22.0772   34.8587   26.8442
after63->+1%     0.0607    0.0731    0.0091    0.0331   -0.0031   -0.0032    0.0006    0.0017    0.0262    0.0085    0.1055    0.0788   25.7126   22.2806   34.9745   26.9622
decay 10->0      0.0611    0.0730    0.0138    0.0364   -0.0027   -0.0033    0.0052    0.0050    0.0247    0.0079    0.0998    0.0729   23.9109   20.5241   33.0679   25.2226
after42->+3%     0.0599    0.0725    0.0094    0.0340   -0.0039   -0.0038    0.0009    0.0025    0.0251    0.0082    0.1028    0.0754   24.7913   21.3052   34.1368   26.2664
after42->+1%     0.0588    0.0714    0.0092    0.0340   -0.0050   -0.0049    0.0006    0.0026    0.0244    0.0077    0.0995    0.0723   23.9866   20.4857   33.4354   25.7712
after63->-5%     0.0585    0.0705    0.0090    0.0338   -0.0053   -0.0058    0.0005    0.0024    0.0241    0.0076    0.0974    0.0710   24.4254   21.0184   33.7323   26.0748
after21->+5%     0.0579    0.0699    0.0090    0.0336   -0.0059   -0.0064    0.0005    0.0021    0.0239    0.0074    0.0999    0.0714   23.4975   20.0695   33.0743   25.1855
after63->-10%    0.0566    0.0685    0.0087    0.0336   -0.0072   -0.0078    0.0002    0.0022    0.0218    0.0068    0.0884    0.0633   23.4727   20.1055   32.6101   25.3342
after42->-5%     0.0552    0.0680    0.0080    0.0333   -0.0086   -0.0083   -0.0005    0.0019    0.0211    0.0061    0.0874    0.0608   21.6782   18.2879   31.1848   24.1304
after21->+3%     0.0547    0.0666    0.0081    0.0333   -0.0091   -0.0097   -0.0004    0.0019    0.0225    0.0067    0.0943    0.0660   21.9902   18.6811   31.6413   24.0046
after63->-20%    0.0542    0.0660    0.0077    0.0330   -0.0096   -0.0103   -0.0009    0.0016    0.0156    0.0049    0.0659    0.0453   21.9589   18.9189   30.2587   23.6476
decay 10->-10    0.0543    0.0658    0.0117    0.0355   -0.0095   -0.0105    0.0031    0.0041    0.0215    0.0065    0.0870    0.0601   20.9976   17.7479   30.0161   22.6612
after42->-10%    0.0525    0.0654    0.0070    0.0320   -0.0113   -0.0109   -0.0015    0.0006    0.0182    0.0052    0.0747    0.0517   20.2792   17.1328   29.2028   22.7689
after21->+1%     0.0516    0.0635    0.0071    0.0320   -0.0122   -0.0128   -0.0014    0.0006    0.0210    0.0059    0.0884    0.0618   20.5319   17.3472   30.1808   22.9625
after10->+5%     0.0523    0.0635    0.0080    0.0301   -0.0115   -0.0128   -0.0006   -0.0013    0.0221    0.0069    0.0923    0.0671   21.3138   18.2006   30.3656   23.0303
after42->-20%    0.0496    0.0624    0.0049    0.0311   -0.0142   -0.0139   -0.0037   -0.0003    0.0110    0.0036    0.0477    0.0292   18.4662   16.0984   25.3790   19.8260
after10->+3%     0.0465    0.0575    0.0063    0.0287   -0.0173   -0.0188   -0.0022   -0.0028    0.0200    0.0058    0.0834    0.0593   19.0763   16.2047   27.8314   20.9513
after5->+5%      0.0461    0.0563    0.0067    0.0259   -0.0177   -0.0200   -0.0019   -0.0055    0.0203    0.0062    0.0843    0.0613   19.2284   16.3441   27.5145   20.5629
after21->-5%     0.0434    0.0547    0.0036    0.0288   -0.0204   -0.0216   -0.0050   -0.0026    0.0163    0.0042    0.0700    0.0454   16.8741   14.2908   25.7637   19.6063
decay 10->-30    0.0437    0.0545    0.0072    0.0299   -0.0201   -0.0218   -0.0013   -0.0015    0.0122    0.0028    0.0538    0.0349   16.3604   13.6570   24.4009   18.5801
after10->+1%     0.0411    0.0519    0.0048    0.0258   -0.0227   -0.0244   -0.0038   -0.0056    0.0181    0.0049    0.0743    0.0536   17.0172   14.4149   25.2985   19.1811
after21->-10%    0.0392    0.0497    0.0016    0.0255   -0.0246   -0.0266   -0.0070   -0.0059    0.0110    0.0027    0.0532    0.0345   14.8711   12.8493   22.2973   17.3385
after5->+3%      0.0382    0.0476    0.0041    0.0228   -0.0256   -0.0287   -0.0044   -0.0086    0.0173    0.0049    0.0724    0.0512   16.2669   13.8866   23.9144   17.7068
after21->-20%    0.0344    0.0449   -0.0014    0.0222   -0.0294   -0.0314   -0.0099   -0.0093    0.0053    0.0015    0.0247    0.0146   13.0094   11.7031   16.9296   13.7493
after5->+1%      0.0309    0.0393    0.0020    0.0188   -0.0329   -0.0370   -0.0066   -0.0126    0.0142    0.0040    0.0606    0.0430   13.5475   11.7059   20.4220   15.1750
after10->-5%     0.0295    0.0384    0.0001    0.0204   -0.0343   -0.0379   -0.0084   -0.0110    0.0113    0.0031    0.0485    0.0338   12.1235   10.5615   18.3991   14.2585
after10->-10%    0.0240    0.0321   -0.0021    0.0170   -0.0398   -0.0442   -0.0107   -0.0144    0.0068    0.0020    0.0302    0.0219    9.9822    8.8840   14.1802   11.6639
after10->-20%    0.0196    0.0278   -0.0047    0.0144   -0.0442   -0.0485   -0.0133   -0.0170    0.0027    0.0007    0.0100    0.0072    8.4041    7.7926    9.8161    8.7150
after5->-5%      0.0161    0.0219   -0.0034    0.0109   -0.0477   -0.0544   -0.0119   -0.0206    0.0068    0.0019    0.0310    0.0207    8.1019    7.3193   12.1203    9.5359
after5->-10%     0.0105    0.0151   -0.0055    0.0063   -0.0533   -0.0612   -0.0140   -0.0251    0.0030    0.0009    0.0154    0.0106    6.1327    5.6663    8.4191    7.1231
after5->-20%     0.0068    0.0111   -0.0074    0.0031   -0.0570   -0.0652   -0.0159   -0.0284    0.0010    0.0002    0.0037    0.0029    5.2499    5.0217    5.7445    5.3823
```
## B. Four eras: signal, declining target, longer holding, regime variables
```
(694893, 27) 2414
exit rules and the VIX signal by era (no fundamental filter)
1998-2003 VIX>=24.5 n   40747 stocks  308 days  625 net126 +0.0371 hit 0.902 lost>30% 0.071 | decay -0.0006 lost30 0.065 | 189d +0.0009 252d +0.0028 63d -0.0050
1998-2003 VIX<24.5  n   43279 stocks  325 days  781 net126 -0.0404 hit 0.773 lost>30% 0.171 | decay +0.0032 lost30 0.160 | 189d -0.0075 252d -0.0124 63d +0.0038
2004-2012 VIX>=24.5 n   46997 stocks  526 days  528 net126 +0.0390 hit 0.872 lost>30% 0.057 | decay -0.0020 lost30 0.053 | 189d +0.0079 252d +0.0129 63d -0.0145
2004-2012 VIX<24.5  n   29078 stocks  370 days 1737 net126 -0.0277 hit 0.762 lost>30% 0.155 | decay +0.0067 lost30 0.141 | 189d +0.0025 252d +0.0047 63d +0.0047
2013-2020 VIX>=24.5 n   68728 stocks 1174 days  217 net126 +0.0692 hit 0.943 lost>30% 0.023 | decay +0.0005 lost30 0.020 | 189d +0.0076 252d +0.0079 63d -0.0116
2013-2020 VIX<24.5  n   81293 stocks  847 days 1798 net126 +0.0102 hit 0.837 lost>30% 0.105 | decay +0.0058 lost30 0.095 | 189d +0.0000 252d +0.0011 63d -0.0107
2021-2026 VIX>=24.5 n   66287 stocks 1583 days  213 net126 +0.0156 hit 0.870 lost>30% 0.101 | decay +0.0058 lost30 0.091 | 189d +0.0016 252d -0.0021 63d +0.0002
2021-2026 VIX<24.5  n  318484 stocks 1875 days 1154 net126 -0.0302 hit 0.798 lost>30% 0.163 | decay +0.0095 lost30 0.150 | 189d -0.0026 252d -0.0056 63d +0.0028

signal days: Spearman of the daily mean result with regime variables by era | mean result low / mid / high third
vix          +0.34 +0.18 +0.43 +0.17 | +0.024/+0.046/+0.068 | +0.030/+0.013/+0.041 | +0.052/+0.061/+0.072 | +0.002/-0.000/+0.025
spx_dd       -0.33 -0.39 -0.26 -0.04 | +0.070/+0.035/+0.033 | +0.052/+0.019/+0.012 | +0.074/+0.047/+0.064 | +0.019/+0.005/+0.002
spx_ma200    -0.15 -0.25 -0.08 -0.16 | +0.055/+0.044/+0.039 | +0.040/+0.023/+0.020 | +0.063/+0.055/+0.066 | +0.030/-0.000/-0.003
tnx_chg126   -0.06 -0.18 -0.04 -0.17 | +0.060/+0.038/+0.039 | +0.044/+0.042/-0.003 | +0.066/+0.062/+0.057 | +0.024/+0.004/-0.001
ndx_ma200    -0.01 -0.22 -0.04 -0.10 | +0.043/+0.052/+0.043 | +0.041/+0.022/+0.020 | +0.058/+0.059/+0.067 | +0.030/-0.010/+0.006
vix_chg5     -0.08 -0.03 -0.16 -0.07 | +0.052/+0.045/+0.040 | +0.034/+0.035/+0.015 | +0.065/+0.067/+0.053 | +0.021/+0.007/-0.001
vix_days63   +0.41 +0.44 +0.17 -0.03 | +0.021/+0.044/+0.073 | -0.020/+0.044/+0.058 | +0.043/+0.077/+0.065 | +0.014/-0.013/+0.026
spx_r252     -0.21 -0.35 -0.12 +0.03 | +0.065/+0.027/+0.045 | +0.052/+0.018/+0.013 | +0.063/+0.059/+0.063 | +0.007/+0.021/-0.001
vix_ma63     -0.07 -0.28 -0.03 +0.15 | +0.056/+0.044/+0.037 | +0.050/+0.042/-0.009 | +0.065/+0.074/+0.046 | +0.008/+0.001/+0.018
vix_max20    -0.03 +0.11 -0.11 -0.20 | +0.048/+0.052/+0.038 | +0.024/+0.037/+0.023 | +0.063/+0.065/+0.057 | +0.028/+0.002/-0.004
spx_r5       -0.03 -0.08 +0.11 -0.03 | +0.048/+0.041/+0.049 | +0.027/+0.029/+0.027 | +0.055/+0.062/+0.068 | +0.015/+0.000/+0.011
slope        +0.20 -0.02 -0.02 -0.18 | +0.026/+0.059/+0.053 | +0.033/+0.042/+0.007 | +0.060/+0.072/+0.053 | +0.014/+0.013/-0.001
vix3m        +nan -0.14 -0.07 +0.23 | +nan/+nan/+nan | +0.042/+0.037/+0.004 | +0.067/+0.062/+0.056 | +0.002/-0.006/+0.030
irx_chg252   +0.01 +0.04 -0.44 -0.33 | +0.040/+0.068/+0.030 | +0.011/+0.051/+0.021 | +0.073/+0.067/+0.045 | +0.028/-0.003/+0.001
ma200_slope  -0.20 -0.37 +0.04 +0.14 | +0.067/+0.016/+0.055 | +0.060/+0.009/+0.014 | +0.061/+0.061/+0.062 | +0.002/+0.023/+0.002
days_high    +0.07 +0.17 -0.28 -0.14 | +0.041/+0.053/+0.045 | +0.014/+0.050/+0.019 | +0.063/+0.071/+0.050 | +0.003/+0.022/+0.002
spx_r21      -0.10 +0.00 +0.07 -0.08 | +0.049/+0.048/+0.040 | +0.017/+0.021/+0.044 | +0.054/+0.062/+0.068 | +0.013/+0.013/-0.000

[exited with code 0]
```
## C. Timing rules from the literature
```
equal weight per case; baseline by era:
{'1998-2003': (0.0371, 0.071, 10), '2004-2012': (0.039, 0.057, 9), '2013-2020': (0.0692, 0.023, 12), '2021-2026': (0.0156, 0.101, 14)}
VIX >=10% below 20d peak                   | 0.50 net +0.003 lost 0.059->0.056 | 0.68 net +0.003 lost 0.075->0.070 | 0.68 net +0.002 lost 0.036->0.032 | 0.52 net +0.011 lost 0.111->0.095 || all: net +0.0038 [-0.0027,+0.0087] lost -0.0064 [-0.0136,+0.0024] ep 44
VIX >=15% below 20d peak                   | 0.32 net +0.002 lost 0.059->0.058 | 0.51 net +0.002 lost 0.075->0.070 | 0.59 net +0.002 lost 0.036->0.032 | 0.37 net +0.018 lost 0.111->0.085 || all: net +0.0041 [-0.0048,+0.0114] lost -0.0073 [-0.0174,+0.0044] ep 44
VIX >= 30                                  | 0.38 net +0.021 lost 0.059->0.032 | 0.55 net -0.001 lost 0.075->0.075 | 0.41 net +0.009 lost 0.036->0.025 | 0.32 net +0.017 lost 0.111->0.086 || all: net +0.0092 [+0.0003,+0.0208] lost -0.0140 [-0.0281,-0.0028] ep 44
VIX >= 35                                  | 0.14 net +0.019 lost 0.059->0.034 | 0.36 net +0.007 lost 0.075->0.064 | 0.25 net +0.013 lost 0.036->0.020 | 0.04 net +0.050 lost 0.111->0.040 || all: net +0.0125 [+0.0034,+0.0322] lost -0.0200 [-0.0433,-0.0081] ep 44
no tightening (3m bill 12m change <= 0.25) | 0.83 net +0.008 lost 0.059->0.048 | 1.00 net +0.000 lost 0.075->0.075 | 0.88 net +0.001 lost 0.036->0.034 | 0.37 net +0.017 lost 0.111->0.086 || all: net +0.0061 [+0.0010,+0.0137] lost -0.0091 [-0.0197,-0.0017] ep 44
SPX above 200d avg                         | 0.31 net -0.007 lost 0.059->0.072 | 0.22 net -0.004 lost 0.075->0.085 | 0.51 net -0.000 lost 0.036->0.037 | 0.18 net -0.020 lost 0.111->0.138 || all: net -0.0008 [-0.0213,+0.0112] lost +0.0040 [-0.0129,+0.0325] ep 44
200d avg rising                            | 0.44 net -0.009 lost 0.059->0.073 | 0.37 net -0.010 lost 0.075->0.090 | 0.71 net +0.000 lost 0.036->0.038 | 0.58 net +0.002 lost 0.111->0.108 || all: net -0.0044 [-0.0183,+0.0053] lost +0.0076 [-0.0055,+0.0256] ep 44
high within 63 days                        | 0.36 net -0.002 lost 0.059->0.064 | 0.22 net -0.029 lost 0.075->0.116 | 0.62 net +0.007 lost 0.036->0.029 | 0.47 net +0.009 lost 0.111->0.098 || all: net -0.0010 [-0.0180,+0.0119] lost +0.0038 [-0.0131,+0.0266] ep 44
VIX spike (>=1.2x 63d mean)                | 0.26 net -0.006 lost 0.059->0.068 | 0.32 net -0.039 lost 0.075->0.130 | 0.44 net -0.008 lost 0.036->0.049 | 0.51 net +0.005 lost 0.111->0.102 || all: net -0.0158 [-0.0316,+0.0002] lost +0.0227 [+0.0006,+0.0446] ep 44
VIX/VIX3M >= 1                             | few days | 0.45 net -0.015 lost 0.075->0.097 | 0.43 net -0.004 lost 0.036->0.043 | 0.24 net +0.026 lost 0.111->0.072 || all: net -0.0105 [-0.0245,+0.0068] lost +0.0119 [-0.0106,+0.0299] ep 44
VIX below 24.5 on most of last 63d         | 0.32 net -0.027 lost 0.059->0.097 | 0.35 net -0.047 lost 0.075->0.139 | 0.40 net -0.012 lost 0.036->0.054 | 0.53 net +0.003 lost 0.111->0.107 || all: net -0.0271 [-0.0462,-0.0086] lost +0.0373 [+0.0117,+0.0631] ep 44

worst episodes:
        start        end  days      n    net   lost
ep                                                 
34 2021-11-26 2021-12-06     6   1319 -0.168  0.339
1  1998-06-15 1998-06-16     2     11 -0.113  0.364
17 2011-03-16 2011-03-17     2     28 -0.100  0.286
9  2002-02-04 2002-02-07     4    122 -0.092  0.230
33 2021-09-20 2021-09-20     1    172 -0.086  0.256
25 2018-03-23 2018-03-23     1     57 -0.054  0.193
42 2025-10-16 2025-10-16     1    418 -0.053  0.194
28 2019-08-05 2019-08-05     1     44 -0.041  0.227
37 2022-08-26 2022-12-12    51  11255 -0.019  0.152
35 2022-01-20 2022-03-17    31   7963 -0.005  0.131

per episode (equal weight) 44
          first day  weekly fifths, rest cash  weekly mean  all days
mean        -0.0158                    0.0028      -0.0040    0.0124
std          0.0773                    0.0440       0.0657    0.0556
min         -0.2689                   -0.1279      -0.1655   -0.1710
<lambda>    -0.1391                   -0.0715      -0.1342   -0.0990
```
## D. Waiting rule chosen on 1998-2012 only, checked on 2013-2026 (the strictly chosen rule '30+ signal days of last 63' did NOT hold up in 2021-2026)
```
selection period 1998-2012 | check period 2013-2026 (daily means, no fundamental filter)
                      rule  old net  old lost  old share  old ep  new net  new lost  new share  new ep
30+ signal days of last 63   0.0553    0.0426     0.6907      11   0.0387    0.0683     0.5744       6
20+ signal days of last 42   0.0513    0.0475     0.7368      12   0.0516    0.0488     0.5023       7
15+ signal days of last 21   0.0490    0.0508     0.7116      11   0.0520    0.0487     0.5326       7
20+ signal days of last 63   0.0471    0.0534     0.8167      13   0.0390    0.0678     0.6465       7
      VIX>=35 or 20+ of 63   0.0466    0.0539     0.8410      13   0.0408    0.0654     0.7047      11
                   VIX>=30   0.0449    0.0554     0.4596      11   0.0507    0.0515     0.3674      13
10+ signal days of last 21   0.0444    0.0568     0.8245      13   0.0442    0.0601     0.6465       9
      VIX>=35 or 10+ of 21   0.0444    0.0569     0.8323      13   0.0444    0.0598     0.6814      12
 8+ signal days of last 10   0.0444    0.0572     0.7724      13   0.0484    0.0538     0.6349       9
                   VIX>=35   0.0443    0.0542     0.2424       6   0.0721    0.0231     0.1465       9
      VIX>=30 or 20+ of 63   0.0442    0.0570     0.8714      13   0.0412    0.0649     0.7605      13
10+ signal days of last 42   0.0439    0.0577     0.8914      13   0.0400    0.0669     0.7744      11
                   VIX>=27   0.0433    0.0588     0.6942      15   0.0390    0.0675     0.6442      16
      VIX>=30 or 10+ of 21   0.0425    0.0594     0.8514      13   0.0434    0.0615     0.7419      13
 5+ signal days of last 21   0.0415    0.0610     0.9305      14   0.0419    0.0637     0.8186      13
       VIX>=35 or 5+ of 21   0.0414    0.0611     0.9314      14   0.0416    0.0642     0.8326      14
 5+ signal days of last 10   0.0413    0.0613     0.8871      14   0.0429    0.0621     0.7698      13
       VIX>=30 or 5+ of 21   0.0412    0.0613     0.9374      14   0.0405    0.0659     0.8488      14
      VIX>=35 or 10+ of 63   0.0404    0.0621     0.9305      15   0.0400    0.0669     0.8209      13
10+ signal days of last 63   0.0403    0.0621     0.9244      15   0.0399    0.0671     0.7930      11
 3+ signal days of last 21   0.0401    0.0631     0.9661      16   0.0398    0.0671     0.8977      17
      VIX>=30 or 10+ of 63   0.0401    0.0625     0.9401      15   0.0396    0.0674     0.8442      14
 3+ signal days of last 10   0.0400    0.0633     0.9479      16   0.0401    0.0664     0.8651      16
 5+ signal days of last 42   0.0393    0.0638     0.9635      15   0.0396    0.0674     0.8814      14
 5+ signal days of last 63   0.0390    0.0644     0.9731      16   0.0391    0.0680     0.8907      15
                  baseline   0.0376    0.0667     1.0000      19   0.0354    0.0731     1.0000      25

chosen on 1998-2012 (best net among rules keeping >=50% of signal days): 30+ signal days of last 63
no fundamental filter    1998-2003 30+ signal days of last 63   net +0.0460 -> +0.0586 change CI [+0.0009,+0.0288] lost>30% 0.059 -> 0.042 CI [-0.040,-0.002] hit 0.915->0.934 days kept 440/625 episodes 10; skipped net +0.0158 lost 0.101
no fundamental filter    1998-2003 VIX>=30                      net +0.0460 -> +0.0668 change CI [+0.0108,+0.0443] lost>30% 0.059 -> 0.032 CI [-0.059,-0.014] hit 0.915->0.954 days kept 238/625 episodes 10; skipped net +0.0331 lost 0.077
no fundamental filter    2004-2012 30+ signal days of last 63   net +0.0276 -> +0.0511 change CI [+0.0101,+0.0476] lost>30% 0.075 -> 0.043 CI [-0.074,-0.012] hit 0.856->0.897 days kept 355/526 episodes 9; skipped net -0.0210 lost 0.142
no fundamental filter    2004-2012 VIX>=30                      net +0.0276 -> +0.0269 change CI [-0.0513,+0.0157] lost>30% 0.075 -> 0.075 CI [-0.021,+0.063] hit 0.856->0.854 days kept 291/526 episodes 9; skipped net +0.0286 lost 0.076
no fundamental filter    2013-2020 30+ signal days of last 63   net +0.0616 -> +0.0695 change CI [+0.0020,+0.0299] lost>30% 0.036 -> 0.024 CI [-0.036,-0.004] hit 0.939->0.948 days kept 133/217 episodes 12; skipped net +0.0490 lost 0.055
no fundamental filter    2013-2020 VIX>=30                      net +0.0616 -> +0.0702 change CI [-0.0013,+0.0243] lost>30% 0.036 -> 0.025 CI [-0.033,+0.005] hit 0.939->0.954 days kept 89/217 episodes 12; skipped net +0.0556 lost 0.044
no fundamental filter    2021-2026 30+ signal days of last 63   net +0.0087 -> +0.0028 change CI [-0.0288,+0.0452] lost>30% 0.111 -> 0.120 CI [-0.058,+0.042] hit 0.858->0.849 days kept 114/213 episodes 14; skipped net +0.0155 lost 0.101
no fundamental filter    2021-2026 VIX>=30                      net +0.0087 -> +0.0256 change CI [+0.0033,+0.0307] lost>30% 0.111 -> 0.086 CI [-0.045,-0.005] hit 0.858->0.888 days kept 69/213 episodes 14; skipped net +0.0006 lost 0.123
no fundamental filter    2013-2026 30+ signal days of last 63   net +0.0354 -> +0.0387 change CI [-0.0185,+0.0300] lost>30% 0.073 -> 0.068 CI [-0.041,+0.027] hit 0.899->0.902 days kept 247/430 episodes 25; skipped net +0.0309 lost 0.080
no fundamental filter    2013-2026 VIX>=30                      net +0.0354 -> +0.0507 change CI [+0.0021,+0.0233] lost>30% 0.073 -> 0.052 CI [-0.033,-0.003] hit 0.899->0.925 days kept 158/430 episodes 25; skipped net +0.0265 lost 0.086
with fundamental filter  2013-2020 30+ signal days of last 63   net +0.0736 -> +0.0774 change CI [-0.0001,+0.0131] lost>30% 0.016 -> 0.012 CI [-0.011,+0.002] hit 0.952->0.955 days kept 133/211 episodes 10; skipped net +0.0671 lost 0.023
with fundamental filter  2013-2020 VIX>=30                      net +0.0736 -> +0.0749 change CI [-0.0019,+0.0091] lost>30% 0.016 -> 0.012 CI [-0.010,+0.006] hit 0.952->0.954 days kept 89/211 episodes 10; skipped net +0.0726 lost 0.019
with fundamental filter  2021-2026 30+ signal days of last 63   net +0.0214 -> +0.0175 change CI [-0.0306,+0.0310] lost>30% 0.098 -> 0.103 CI [-0.046,+0.043] hit 0.860->0.851 days kept 114/213 episodes 14; skipped net +0.0259 lost 0.094
with fundamental filter  2021-2026 VIX>=30                      net +0.0214 -> +0.0334 change CI [-0.0089,+0.0310] lost>30% 0.098 -> 0.081 CI [-0.047,+0.015] hit 0.860->0.888 days kept 69/213 episodes 14; skipped net +0.0156 lost 0.107
with fundamental filter  2013-2026 30+ signal days of last 63   net +0.0474 -> +0.0497 change CI [-0.0190,+0.0231] lost>30% 0.057 -> 0.054 CI [-0.035,+0.028] hit 0.906->0.907 days kept 247/424 episodes 23; skipped net +0.0441 lost 0.063
with fundamental filter  2013-2026 VIX>=30                      net +0.0474 -> +0.0568 change CI [-0.0077,+0.0190] lost>30% 0.057 -> 0.042 CI [-0.030,+0.014] hit 0.906->0.925 days kept 158/424 episodes 23; skipped net +0.0418 lost 0.067

by position inside the episode (n-th signal day), all eras
                net                lost                days                  ep          
          1998-2012 2013-2026 1998-2012 2013-2026 1998-2012 2013-2026 1998-2012 2013-2026
nth                                                                                      
(0, 1]       -0.033    -0.003     0.176     0.126        19        25        19        25
(1, 3]       -0.013     0.006     0.136     0.114        34        35        18        18
(3, 5]        0.011     0.022     0.108     0.096        30        27        16        14
(5, 10]      -0.007     0.026     0.124     0.088        69        58        14        13
(10, 20]     -0.007     0.029     0.129     0.084       118        81        12        11
(20, 40]      0.032     0.048     0.075     0.056       211        95        11         6
(40, 999]     0.058     0.056     0.039     0.041       670       109        10         4

now:               vix  c10   c21   c42   c63
Date                                    
2026-12-11  23.25  1.0   8.0  10.0  10.0
2026-12-14  24.61  2.0   9.0  11.0  11.0
2026-12-15  25.35  3.0  10.0  12.0  12.0
```
## E. Money per crisis episode under different entry timing
```
money result per crisis episode (cash earns 0; nan = never invested); daily basket = average candidate, net of fees
1998-2012 episodes 19
  all money on 1st signal day          invested in 19 | mean per episode -0.0331 | mean when invested -0.0331 | worst -0.166 | losing episodes 12 | sum over episodes -0.629
  all on the 4th signal day            invested in 16 | mean per episode -0.0008 | mean when invested -0.0009 | worst -0.063 | losing episodes 8 | sum over episodes -0.014
  all on the 6th signal day            invested in 14 | mean per episode +0.0157 | mean when invested +0.0213 | worst -0.184 | losing episodes 5 | sum over episodes +0.298
  all on the 11th signal day           invested in 12 | mean per episode -0.0168 | mean when invested -0.0265 | worst -0.259 | losing episodes 6 | sum over episodes -0.318
  all on first day with VIX>=30        invested in 11 | mean per episode +0.0147 | mean when invested +0.0254 | worst -0.053 | losing episodes 3 | sum over episodes +0.279
  VIX>=30 or 11th day                  invested in 12 | mean per episode +0.0071 | mean when invested +0.0113 | worst -0.066 | losing episodes 5 | sum over episodes +0.135
  fifths on days 1,6,11,16,21          invested in 19 | mean per episode -0.0065 | mean when invested -0.0065 | worst -0.119 | losing episodes 10 | sum over episodes -0.124
  tenths on the first 10 signal days   invested in 19 | mean per episode -0.0067 | mean when invested -0.0067 | worst -0.179 | losing episodes 9 | sum over episodes -0.127
2013-2026 episodes 25
  all money on 1st signal day          invested in 25 | mean per episode -0.0026 | mean when invested -0.0026 | worst -0.269 | losing episodes 11 | sum over episodes -0.066
  all on the 4th signal day            invested in 14 | mean per episode +0.0079 | mean when invested +0.0141 | worst -0.197 | losing episodes 4 | sum over episodes +0.197
  all on the 6th signal day            invested in 13 | mean per episode +0.0169 | mean when invested +0.0324 | worst -0.104 | losing episodes 3 | sum over episodes +0.422
  all on the 11th signal day           invested in 11 | mean per episode +0.0014 | mean when invested +0.0033 | worst -0.155 | losing episodes 4 | sum over episodes +0.036
  all on first day with VIX>=30        invested in 13 | mean per episode +0.0103 | mean when invested +0.0198 | worst -0.169 | losing episodes 5 | sum over episodes +0.257
  VIX>=30 or 11th day                  invested in 14 | mean per episode +0.0050 | mean when invested +0.0089 | worst -0.169 | losing episodes 6 | sum over episodes +0.125
  fifths on days 1,6,11,16,21          invested in 25 | mean per episode +0.0084 | mean when invested +0.0084 | worst -0.075 | losing episodes 9 | sum over episodes +0.209
  tenths on the first 10 signal days   invested in 25 | mean per episode +0.0089 | mean when invested +0.0089 | worst -0.103 | losing episodes 9 | sum over episodes +0.222
all episodes 44
  all money on 1st signal day          invested in 44 | mean per episode -0.0158 | mean when invested -0.0158 | worst -0.269 | losing episodes 23 | sum over episodes -0.695
  all on the 4th signal day            invested in 30 | mean per episode +0.0041 | mean when invested +0.0061 | worst -0.197 | losing episodes 12 | sum over episodes +0.182
  all on the 6th signal day            invested in 27 | mean per episode +0.0164 | mean when invested +0.0266 | worst -0.184 | losing episodes 8 | sum over episodes +0.720
  all on the 11th signal day           invested in 23 | mean per episode -0.0064 | mean when invested -0.0123 | worst -0.259 | losing episodes 10 | sum over episodes -0.282
  all on first day with VIX>=30        invested in 24 | mean per episode +0.0122 | mean when invested +0.0223 | worst -0.169 | losing episodes 8 | sum over episodes +0.536
  VIX>=30 or 11th day                  invested in 26 | mean per episode +0.0059 | mean when invested +0.0100 | worst -0.169 | losing episodes 11 | sum over episodes +0.260
  fifths on days 1,6,11,16,21          invested in 44 | mean per episode +0.0019 | mean when invested +0.0019 | worst -0.119 | losing episodes 19 | sum over episodes +0.085
  tenths on the first 10 signal days   invested in 44 | mean per episode +0.0022 | mean when invested +0.0022 | worst -0.179 | losing episodes 18 | sum over episodes +0.095
```
