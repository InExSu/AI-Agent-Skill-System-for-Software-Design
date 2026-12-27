# Разложение процедуры на шаги RWD

Применяйте при явном выборе RWD или принятом в проекте соглашении.
Сначала зафиксируйте наблюдаемый контракт исходной функции и порядок эффектов.

1. Назовите операции одним глаголом с объектом. Например, найти лист, прочитать
   строки, разобрать данные, записать журнал. Оставьте локальную проверку
   рядом с потребителем. Повторяющийся расчёт вынесите в чистую функцию.
2. Для каждого шага укажите читаемые поля и владельца записи. Сохраните
   сигнатуру публичной функции и значения при пустом входе.
3. Исполняйте шаги через общий вызов. Ошибка останавливает следующие шаги.
   Обычный выход из одного шага не завершает цепочку. Проверьте, что на пустом
   входе более поздний шаг не создаёт результат и не пишет журнал.
4. Сравните старый и новый вызов на обычных данных, на пустых строках, при
   отсутствии листа и отказе чтения. Сверьте результат, ошибку и число записей.

## Пример для JavaScript

В этом примере используется локальная функция `rwd(step, ns)`, пропускающая
шаг при установленном `ns.s_Error`. Здесь отсутствие ошибки обозначено `null`.
Это соглашение примера. В [адаптере ДРАКОН](../drakon-4-code/examples/project-js/README.md)
действует собственный контракт.


### До разбиения

```javascript
function processSpreadsheet(url, sheetName) {
  const sheet = SpreadsheetApp.openByUrl(url).getSheetByName(sheetName);
  if (!sheet) throw new Error('Sheet not found');
  const data = sheet.getDataRange().getValues();
  if (data.length < 2) return;
  const headers = data[0];
  const rows = data.slice(1);
  const result = [];
  for (const row of rows) {
    if (!row[0]) continue;
    const obj = {};
    for (let i = 0; i < headers.length; i++) {
      obj[headers[i]] = row[i];
    }
    obj._row = result.length + 2;
    result.push(obj);
  }
  console.log('Processed ' + result.length + ' rows');
  return result;
}
```

### После разбиения

```javascript
function rwd(step, ns) {
  if (ns.s_Error === null) step(ns);
}

function getSheet_RWD(ns) {
  ns.o_sheet = SpreadsheetApp.openByUrl(ns.s_Url).getSheetByName(ns.s_SheetName);
  if (!ns.o_sheet) { ns.s_Error = 'Sheet not found'; return; }
}

function readData_RWD(ns) {
  ns.a_Data = ns.o_sheet.getDataRange().getValues();
}

function parseRows_RWD(ns) {
  if (ns.a_Data.length < 2) return;
  const a_Headers = ns.a_Data[0];
  const a_Rows = ns.a_Data.slice(1);
  ns.a_Result = [];
  for (const row of a_Rows) {
    if (!row[0]) continue;
    const obj = {};
    for (let i = 0; i < a_Headers.length; i++) obj[a_Headers[i]] = row[i];
    obj._row = ns.a_Result.length + 2;
    ns.a_Result.push(obj);
  }
}

function logResult_RWD(ns) {
  if (!ns.a_Result) return;
  console.log('Processed ' + ns.a_Result.length + ' rows');
}

// Orchestrator — same name, same signature, callers unchanged
function processSpreadsheet(url, sheetName) {
  const ns = { s_Url: url, s_SheetName: sheetName, a_Result: undefined, s_Error: null };
  rwd(getSheet_RWD, ns);
  rwd(readData_RWD, ns);
  rwd(parseRows_RWD, ns);
  rwd(logResult_RWD, ns);
  if (ns.s_Error) throw new Error(ns.s_Error);
  return ns.a_Result;
}
```
