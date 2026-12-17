# Összevetés alapmodellekkel

Készült: 2026-12-14 14:41. Tesztidőszak: 2018-01-01-tól, előre haladó kiértékelés (minden év csak a korábban lezárult kimenetekből kalibrálva). 815 NASDAQ-részvény, 6 horizont × 10 célár.


## elérés napon belül (végső kalibráció: group, 1,297,150 eset)


**2018–2026**

| Módszer | Brier | Log-veszteség | Brier-skill | ECE | AUC |
|---|---|---|---|---|---|
| Modell (végső) | 0.12392 | 0.3865 | +0.094 | 0.0049 | 0.904 |
| Modell (nyers) | 0.12393 | 0.3867 | +0.094 | 0.0171 | 0.904 |
| Modell GARCH-csal (TimesFM nélkül) | 0.12483 | 0.3896 | +0.087 | 0.0064 | 0.903 |
| Képlet (múltbeli vol.) | 0.12468 | 0.3900 | +0.088 | 0.0111 | 0.903 |
| Képlet, kalibrálatlan | 0.12537 | 0.3960 | +0.083 | 0.0116 | 0.902 |
| Saját múltbeli gyakoriság | 0.13348 | 0.4146 | +0.024 | 0.0097 | 0.889 |
| Klimatológia | 0.13672 | 0.4256 | +0.000 | 0.0356 | 0.888 |

**2018–2020**

| Módszer | Brier | Log-veszteség | Brier-skill | ECE | AUC |
|---|---|---|---|---|---|
| Modell (végső) | 0.12195 | 0.3811 | +0.123 | 0.0221 | 0.907 |
| Modell (nyers) | 0.12072 | 0.3782 | +0.132 | 0.0050 | 0.908 |
| Modell GARCH-csal (TimesFM nélkül) | 0.12222 | 0.3830 | +0.121 | 0.0249 | 0.907 |
| Képlet (múltbeli vol.) | 0.12156 | 0.3808 | +0.126 | 0.0159 | 0.907 |
| Képlet, kalibrálatlan | 0.12136 | 0.3842 | +0.128 | 0.0197 | 0.908 |
| Saját múltbeli gyakoriság | 0.12911 | 0.4041 | +0.072 | 0.0245 | 0.897 |
| Klimatológia | 0.13911 | 0.4325 | +0.000 | 0.0437 | 0.886 |

**2021–2026**

| Módszer | Brier | Log-veszteség | Brier-skill | ECE | AUC |
|---|---|---|---|---|---|
| Modell (végső) | 0.12465 | 0.3885 | +0.082 | 0.0067 | 0.903 |
| Modell (nyers) | 0.12512 | 0.3899 | +0.079 | 0.0218 | 0.903 |
| Modell GARCH-csal (TimesFM nélkül) | 0.12580 | 0.3920 | +0.074 | 0.0103 | 0.901 |
| Képlet (múltbeli vol.) | 0.12585 | 0.3934 | +0.074 | 0.0104 | 0.901 |
| Képlet, kalibrálatlan | 0.12686 | 0.4003 | +0.066 | 0.0105 | 0.900 |
| Saját múltbeli gyakoriság | 0.13512 | 0.4185 | +0.005 | 0.0145 | 0.886 |
| Klimatológia | 0.13583 | 0.4230 | +0.000 | 0.0326 | 0.889 |

**A modell előnye (alapmodell Brier − modell Brier; pozitív = a modell jobb)**

| Alapmodell | Időszak | Különbség | 95%-os hibahatár | DM t | p |
|---|---|---|---|---|---|
| Modell (nyers) | 2018–2026 | +0.00001 | [-0.00121, +0.00104] | -0.11 | 0.913 |
| Modell (nyers) | 2018–2020 | -0.00123 | [-0.00299, +0.00152] | -0.92 | 0.359 |
| Modell (nyers) | 2021–2026 | +0.00047 | [-0.00022, +0.00139] | 1.47 | 0.142 |
| Modell GARCH-csal (TimesFM nélkül) | 2018–2026 | +0.00092 | [+0.00047, +0.00141] | 4.48 | 7.35e-06 |
| Modell GARCH-csal (TimesFM nélkül) | 2018–2020 | +0.00027 | [-0.00031, +0.00064] | 2.55 | 0.0107 |
| Modell GARCH-csal (TimesFM nélkül) | 2021–2026 | +0.00116 | [+0.00066, +0.00170] | 4.27 | 1.93e-05 |
| Képlet (múltbeli vol.) | 2018–2026 | +0.00077 | [-0.00037, +0.00157] | 1.21 | 0.225 |
| Képlet (múltbeli vol.) | 2018–2020 | -0.00039 | [-0.00255, +0.00130] | -0.26 | 0.792 |
| Képlet (múltbeli vol.) | 2021–2026 | +0.00120 | [+0.00013, +0.00195] | 2.16 | 0.0309 |
| Képlet, kalibrálatlan | 2018–2026 | +0.00145 | [-0.00055, +0.00309] | 1.70 | 0.0886 |
| Képlet, kalibrálatlan | 2018–2020 | -0.00060 | [-0.00242, +0.00097] | 0.21 | 0.83 |
| Képlet, kalibrálatlan | 2021–2026 | +0.00222 | [-0.00022, +0.00401] | 1.93 | 0.0536 |
| Saját múltbeli gyakoriság | 2018–2026 | +0.00957 | [+0.00768, +0.01225] | 6.32 | 2.58e-10 |
| Saját múltbeli gyakoriság | 2018–2020 | +0.00716 | [+0.00481, +0.00801] | 5.40 | 6.79e-08 |
| Saját múltbeli gyakoriság | 2021–2026 | +0.01047 | [+0.00828, +0.01332] | 5.88 | 4.11e-09 |
| Klimatológia | 2018–2026 | +0.01281 | [+0.00889, +0.01713] | 5.35 | 8.98e-08 |
| Klimatológia | 2018–2020 | +0.01716 | [+0.01046, +0.02367] | 3.73 | 0.000191 |
| Klimatológia | 2021–2026 | +0.01118 | [+0.00706, +0.01458] | 4.73 | 2.2e-06 |

**Brier horizontonként (2018–2026)**

| Horizont (nap) | Modell (végső) | Modell (nyers) | Modell GARCH-csal (TimesFM nélkül) | Képlet (múltbeli vol.) | Képlet, kalibrálatlan | Saját múltbeli gyakoriság | Klimatológia |
|---|---|---|---|---|---|---|---|
| 5 | 0.10725 | 0.10730 | 0.10779 | 0.10916 | 0.11020 | 0.10998 | 0.12025 |
| 10 | 0.11572 | 0.11568 | 0.11672 | 0.11767 | 0.11846 | 0.12016 | 0.12983 |
| 21 | 0.12576 | 0.12546 | 0.12710 | 0.12695 | 0.12768 | 0.13189 | 0.13973 |
| 63 | 0.13364 | 0.13369 | 0.13496 | 0.13400 | 0.13412 | 0.14323 | 0.14841 |
| 126 | 0.13387 | 0.13389 | 0.13480 | 0.13348 | 0.13397 | 0.14814 | 0.14595 |
| 252 | 0.12903 | 0.12937 | 0.12933 | 0.12832 | 0.12925 | 0.15143 | 0.13732 |

**90%-os garantált döntési szabály (SGR+ACI, 2023-tól negyedévente előre haladva)**

| Valószínűség | Megválaszolt | Helyes | Esetek |
|---|---|---|---|
| Modell (végső) | 42.6% | 95.5% | 668,890 |
| Képlet (múltbeli vol.) | 42.1% | 95.6% | 668,890 |
| Saját múltbeli gyakoriság | 41.0% | 95.7% | 668,890 |

## elérés záróáron (végső kalibráció: group, 1,297,150 eset)


**2018–2026**

| Módszer | Brier | Log-veszteség | Brier-skill | ECE | AUC |
|---|---|---|---|---|---|
| Modell (végső) | 0.13973 | 0.4246 | +0.051 | 0.0047 | 0.879 |
| Modell (nyers) | 0.14040 | 0.4267 | +0.047 | 0.0282 | 0.880 |
| Modell GARCH-csal (TimesFM nélkül) | 0.14025 | 0.4266 | +0.048 | 0.0060 | 0.878 |
| Képlet (múltbeli vol.) | 0.14017 | 0.4272 | +0.048 | 0.0048 | 0.878 |
| Képlet, kalibrálatlan | 0.14111 | 0.4315 | +0.042 | 0.0113 | 0.877 |
| Saját múltbeli gyakoriság | 0.14908 | 0.4512 | -0.012 | 0.0126 | 0.863 |
| Klimatológia | 0.14731 | 0.4505 | +0.000 | 0.0264 | 0.868 |

**2018–2020**

| Módszer | Brier | Log-veszteség | Brier-skill | ECE | AUC |
|---|---|---|---|---|---|
| Modell (végső) | 0.13507 | 0.4130 | +0.082 | 0.0197 | 0.888 |
| Modell (nyers) | 0.13378 | 0.4099 | +0.090 | 0.0077 | 0.889 |
| Modell GARCH-csal (TimesFM nélkül) | 0.13507 | 0.4142 | +0.082 | 0.0210 | 0.888 |
| Képlet (múltbeli vol.) | 0.13461 | 0.4125 | +0.085 | 0.0128 | 0.888 |
| Képlet, kalibrálatlan | 0.13391 | 0.4126 | +0.090 | 0.0135 | 0.889 |
| Saját múltbeli gyakoriság | 0.14264 | 0.4364 | +0.030 | 0.0287 | 0.876 |
| Klimatológia | 0.14709 | 0.4508 | +0.000 | 0.0377 | 0.871 |

**2021–2026**

| Módszer | Brier | Log-veszteség | Brier-skill | ECE | AUC |
|---|---|---|---|---|---|
| Modell (végső) | 0.14147 | 0.4290 | +0.040 | 0.0123 | 0.877 |
| Modell (nyers) | 0.14287 | 0.4330 | +0.031 | 0.0359 | 0.877 |
| Modell GARCH-csal (TimesFM nélkül) | 0.14219 | 0.4312 | +0.035 | 0.0152 | 0.876 |
| Képlet (múltbeli vol.) | 0.14225 | 0.4327 | +0.035 | 0.0077 | 0.875 |
| Képlet, kalibrálatlan | 0.14380 | 0.4386 | +0.024 | 0.0169 | 0.873 |
| Saját múltbeli gyakoriság | 0.15148 | 0.4567 | -0.028 | 0.0158 | 0.858 |
| Klimatológia | 0.14740 | 0.4504 | +0.000 | 0.0222 | 0.867 |

**A modell előnye (alapmodell Brier − modell Brier; pozitív = a modell jobb)**

| Alapmodell | Időszak | Különbség | 95%-os hibahatár | DM t | p |
|---|---|---|---|---|---|
| Modell (nyers) | 2018–2026 | +0.00067 | [-0.00102, +0.00196] | 0.90 | 0.369 |
| Modell (nyers) | 2018–2020 | -0.00128 | [-0.00370, +0.00206] | -0.61 | 0.543 |
| Modell (nyers) | 2021–2026 | +0.00139 | [+0.00062, +0.00244] | 3.48 | 0.00051 |
| Modell GARCH-csal (TimesFM nélkül) | 2018–2026 | +0.00052 | [+0.00013, +0.00093] | 3.18 | 0.00146 |
| Modell GARCH-csal (TimesFM nélkül) | 2018–2020 | +0.00001 | [-0.00062, +0.00036] | 1.00 | 0.318 |
| Modell GARCH-csal (TimesFM nélkül) | 2021–2026 | +0.00071 | [+0.00031, +0.00116] | 3.60 | 0.000315 |
| Képlet (múltbeli vol.) | 2018–2026 | +0.00044 | [-0.00059, +0.00115] | 0.51 | 0.61 |
| Képlet (múltbeli vol.) | 2018–2020 | -0.00046 | [-0.00260, +0.00095] | -0.49 | 0.621 |
| Képlet (múltbeli vol.) | 2021–2026 | +0.00078 | [-0.00015, +0.00152] | 1.29 | 0.198 |
| Képlet, kalibrálatlan | 2018–2026 | +0.00138 | [-0.00062, +0.00297] | 1.77 | 0.0759 |
| Képlet, kalibrálatlan | 2018–2020 | -0.00116 | [-0.00345, +0.00104] | -0.08 | 0.938 |
| Képlet, kalibrálatlan | 2021–2026 | +0.00232 | [+0.00021, +0.00386] | 2.60 | 0.00946 |
| Saját múltbeli gyakoriság | 2018–2026 | +0.00935 | [+0.00751, +0.01191] | 6.61 | 3.78e-11 |
| Saját múltbeli gyakoriság | 2018–2020 | +0.00757 | [+0.00491, +0.00845] | 5.17 | 2.32e-07 |
| Saját múltbeli gyakoriság | 2021–2026 | +0.01001 | [+0.00792, +0.01261] | 5.89 | 3.96e-09 |
| Klimatológia | 2018–2026 | +0.00758 | [+0.00428, +0.01152] | 3.54 | 0.000407 |
| Klimatológia | 2018–2020 | +0.01202 | [+0.00646, +0.01737] | 2.96 | 0.0031 |
| Klimatológia | 2021–2026 | +0.00592 | [+0.00263, +0.00867] | 2.80 | 0.00518 |

**Brier horizontonként (2018–2026)**

| Horizont (nap) | Modell (végső) | Modell (nyers) | Modell GARCH-csal (TimesFM nélkül) | Képlet (múltbeli vol.) | Képlet, kalibrálatlan | Saját múltbeli gyakoriság | Klimatológia |
|---|---|---|---|---|---|---|---|
| 5 | 0.11053 | 0.11106 | 0.11060 | 0.11150 | 0.11338 | 0.11238 | 0.11641 |
| 10 | 0.12732 | 0.12782 | 0.12789 | 0.12875 | 0.13045 | 0.13080 | 0.13518 |
| 21 | 0.14263 | 0.14281 | 0.14350 | 0.14356 | 0.14502 | 0.14784 | 0.15108 |
| 63 | 0.15447 | 0.15532 | 0.15539 | 0.15465 | 0.15506 | 0.16366 | 0.16402 |
| 126 | 0.15570 | 0.15654 | 0.15634 | 0.15530 | 0.15539 | 0.17061 | 0.16375 |
| 252 | 0.15100 | 0.15220 | 0.15102 | 0.15033 | 0.15017 | 0.17488 | 0.15653 |

**90%-os garantált döntési szabály (SGR+ACI, 2023-tól negyedévente előre haladva)**

| Valószínűség | Megválaszolt | Helyes | Esetek |
|---|---|---|---|
| Modell (végső) | 32.3% | 95.9% | 668,890 |
| Képlet (múltbeli vol.) | 31.8% | 95.9% | 668,890 |
| Saját múltbeli gyakoriság | 29.8% | 96.2% | 668,890 |

## a dátumkor a célár túloldalán (végső kalibráció: blend, 1,297,150 eset)


**2018–2026**

| Módszer | Brier | Log-veszteség | Brier-skill | ECE | AUC |
|---|---|---|---|---|---|
| Modell (végső) | 0.15189 | 0.4503 | +0.017 | 0.0182 | 0.770 |
| Modell (nyers) | 0.15229 | 0.4512 | +0.014 | 0.0339 | 0.773 |
| Modell GARCH-csal (TimesFM nélkül) | 0.15180 | 0.4509 | +0.017 | 0.0166 | 0.770 |
| Képlet (múltbeli vol.) | 0.15304 | 0.4535 | +0.009 | 0.0145 | 0.764 |
| Képlet, kalibrálatlan | 0.15303 | 0.4555 | +0.009 | 0.0207 | 0.763 |
| Saját múltbeli gyakoriság | 0.15748 | 0.4659 | -0.020 | 0.0106 | 0.740 |
| Klimatológia | 0.15447 | 0.4617 | +0.000 | 0.0229 | 0.759 |

**2018–2020**

| Módszer | Brier | Log-veszteség | Brier-skill | ECE | AUC |
|---|---|---|---|---|---|
| Modell (végső) | 0.16038 | 0.4683 | +0.022 | 0.0251 | 0.780 |
| Modell (nyers) | 0.15910 | 0.4659 | +0.030 | 0.0139 | 0.784 |
| Modell GARCH-csal (TimesFM nélkül) | 0.16096 | 0.4708 | +0.018 | 0.0255 | 0.778 |
| Képlet (múltbeli vol.) | 0.16426 | 0.4768 | -0.002 | 0.0401 | 0.769 |
| Képlet, kalibrálatlan | 0.16645 | 0.4853 | -0.015 | 0.0592 | 0.769 |
| Saját múltbeli gyakoriság | 0.16808 | 0.4879 | -0.025 | 0.0419 | 0.753 |
| Klimatológia | 0.16396 | 0.4859 | +0.000 | 0.0333 | 0.770 |

**2021–2026**

| Módszer | Brier | Log-veszteség | Brier-skill | ECE | AUC |
|---|---|---|---|---|---|
| Modell (végső) | 0.14873 | 0.4436 | +0.015 | 0.0310 | 0.766 |
| Modell (nyers) | 0.14975 | 0.4457 | +0.008 | 0.0482 | 0.770 |
| Modell GARCH-csal (TimesFM nélkül) | 0.14839 | 0.4435 | +0.017 | 0.0291 | 0.767 |
| Képlet (múltbeli vol.) | 0.14885 | 0.4448 | +0.014 | 0.0268 | 0.763 |
| Képlet, kalibrálatlan | 0.14802 | 0.4443 | +0.019 | 0.0075 | 0.763 |
| Saját múltbeli gyakoriság | 0.15353 | 0.4577 | -0.017 | 0.0222 | 0.735 |
| Klimatológia | 0.15093 | 0.4527 | +0.000 | 0.0250 | 0.754 |

**A modell előnye (alapmodell Brier − modell Brier; pozitív = a modell jobb)**

| Alapmodell | Időszak | Különbség | 95%-os hibahatár | DM t | p |
|---|---|---|---|---|---|
| Modell (nyers) | 2018–2026 | +0.00040 | [-0.00111, +0.00149] | 0.75 | 0.453 |
| Modell (nyers) | 2018–2020 | -0.00128 | [-0.00289, +0.00134] | -0.62 | 0.532 |
| Modell (nyers) | 2021–2026 | +0.00103 | [-0.00005, +0.00207] | 2.03 | 0.0429 |
| Modell GARCH-csal (TimesFM nélkül) | 2018–2026 | -0.00009 | [-0.00037, +0.00024] | 0.21 | 0.835 |
| Modell GARCH-csal (TimesFM nélkül) | 2018–2020 | +0.00059 | [+0.00026, +0.00077] | 3.33 | 0.000861 |
| Modell GARCH-csal (TimesFM nélkül) | 2021–2026 | -0.00034 | [-0.00051, -0.00023] | -3.25 | 0.00114 |
| Képlet (múltbeli vol.) | 2018–2026 | +0.00115 | [+0.00004, +0.00285] | 1.60 | 0.109 |
| Képlet (múltbeli vol.) | 2018–2020 | +0.00388 | [+0.00191, +0.00756] | 2.39 | 0.0166 |
| Képlet (múltbeli vol.) | 2021–2026 | +0.00013 | [-0.00046, +0.00099] | 0.20 | 0.845 |
| Képlet, kalibrálatlan | 2018–2026 | +0.00113 | [-0.00351, +0.00630] | 0.29 | 0.771 |
| Képlet, kalibrálatlan | 2018–2020 | +0.00607 | [-0.00402, +0.01532] | 1.21 | 0.225 |
| Képlet, kalibrálatlan | 2021–2026 | -0.00071 | [-0.00529, +0.00297] | -0.86 | 0.387 |
| Saját múltbeli gyakoriság | 2018–2026 | +0.00559 | [+0.00413, +0.00785] | 5.16 | 2.44e-07 |
| Saját múltbeli gyakoriság | 2018–2020 | +0.00771 | [+0.00275, +0.01111] | 2.81 | 0.00502 |
| Saját múltbeli gyakoriság | 2021–2026 | +0.00481 | [+0.00363, +0.00608] | 5.52 | 3.4e-08 |
| Klimatológia | 2018–2026 | +0.00258 | [+0.00171, +0.00373] | 6.74 | 1.61e-11 |
| Klimatológia | 2018–2020 | +0.00359 | [+0.00260, +0.00547] | 9.71 | 2.67e-22 |
| Klimatológia | 2021–2026 | +0.00220 | [+0.00124, +0.00344] | 5.02 | 5.05e-07 |

**Brier horizontonként (2018–2026)**

| Horizont (nap) | Modell (végső) | Modell (nyers) | Modell GARCH-csal (TimesFM nélkül) | Képlet (múltbeli vol.) | Képlet, kalibrálatlan | Saját múltbeli gyakoriság | Klimatológia |
|---|---|---|---|---|---|---|---|
| 5 | 0.09682 | 0.09722 | 0.09708 | 0.09736 | 0.09784 | 0.09801 | 0.09912 |
| 10 | 0.11558 | 0.11620 | 0.11590 | 0.11620 | 0.11648 | 0.11734 | 0.11799 |
| 21 | 0.14071 | 0.14122 | 0.14096 | 0.14117 | 0.14165 | 0.14341 | 0.14299 |
| 63 | 0.17055 | 0.17129 | 0.17072 | 0.17080 | 0.17024 | 0.17603 | 0.17273 |
| 126 | 0.19004 | 0.19034 | 0.18972 | 0.19109 | 0.19031 | 0.19929 | 0.19247 |
| 252 | 0.20909 | 0.20884 | 0.20770 | 0.21346 | 0.21342 | 0.22382 | 0.21314 |

**90%-os garantált döntési szabály (SGR+ACI, 2023-tól negyedévente előre haladva)**

| Valószínűség | Megválaszolt | Helyes | Esetek |
|---|---|---|---|
| Modell (végső) | 33.3% | 96.5% | 668,890 |
| Képlet (múltbeli vol.) | 33.3% | 96.4% | 668,890 |
| Saját múltbeli gyakoriság | 30.8% | 96.9% | 668,890 |

Korlátok: csak ma is jegyzett cégek (túlélési torzítás); a modell fejlesztése közben a teljes időszakot többször megnéztük; a kalibrált jelzés-súlyok a teljes mintán készültek (enyhe előretekintés a driftben).
