# SimpleMicrogrid

Для воспроизведения строки `SimpleMicrogrid` из таблицы 1 выполните команды
из этого каталога. Команды подходят для PowerShell и Bash. Для каждого
теста создаётся отдельный каталог вывода.

```sh
mkdir test1
mkdir test2
mkdir test3
mkdir test4
java -jar ../ReflexVCG.jar -s SimpleMicrogrid.rcs -o test1 -e regular -a false -pe true
java -jar ../ReflexVCG.jar -s SimpleMicrogrid.rcs -o test2 -e regular -a true -pe true
java -jar ../ReflexVCG.jar -s SimpleMicrogrid.rcs -o test3 -e regular -a false -pe false
java -jar ../ReflexVCG.jar -s SimpleMicrogrid.rcs -o test4 -e regular -a true -pe false
```