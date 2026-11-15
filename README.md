# ReflexVCG — эксперимент для статьи 2026 года

Ветка `isp-2026` содержит материалы для воспроизведения таблицы 1 статьи
«Применение статического анализа для сокращения количества порождаемых
условий корректности для программ на языке Reflex» (А. Д. Ищенко, И. С. Ануреев).

Ссылка на статью: https://www.ispras.ru/proceedings/isp_38_2026_6-2/isp_38_2026_6-2_21/

Для запуска потребуется Java 17 или новее. В каталоге каждой программы
находится её исходник и README с четырьмя командами и ожидаемым
количеством условий корректности (УК). Время здесь не измеряется.



В тестах 1 и 2 генератор учитывает статус процесса (`-pe true`).
В тестах 3 и 4 эта опция выключена. Статический анализ включён
в тестах 2 и 4 (`-a true`).

## Программы

- [HandDryer]
- [TrainBarrier]
- [TrafficLights]
- [RevolvingDoor]
- [BaggageCarousel]
- [Escalator]
- [Barrier]
- [WashingMachine]
- [Thermopot]
- [WaterHeater]
- [SmartLighting]
- [Fridge]
- [Turnstile]
- [SimpleMicrogrid]
- [Tram]
- [BottleFilling]
- [MassageChair]
- [GasSeparator]
- [Engine]
- [VendingMachine]
