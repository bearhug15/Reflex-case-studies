# VendingMachine

Для воспроизведения строки `VendingMachine` из таблицы 1 выполните команды
из этого каталога. Команды подходят для PowerShell и Bash. Для каждого
теста создаётся отдельный каталог вывода.

```sh
mkdir test1
mkdir test2
mkdir test3
mkdir test4
java -jar ../ReflexVCG.jar -s VendingMachine.rcs -o test1 -e regular -a false -pe true
java -jar ../ReflexVCG.jar -s VendingMachine.rcs -o test2 -e regular -a true -pe true
java -jar ../ReflexVCG.jar -s VendingMachine.rcs -o test3 -e regular -a false -pe false
java -jar ../ReflexVCG.jar -s VendingMachine.rcs -o test4 -e regular -a true -pe false
```