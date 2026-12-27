---
name: noosphere
license: MIT
description: "Назначить владельцев общего состояния ns и отделить его от локальных данных автоматов и чистых вычислений. Shared application state."
---

# Noosphere State (ns) — universal

Архитектура: единый источник истины — объект/массив `ns`, хранящий всё
глобальное состояние системы. Принципы не зависят от языка.

## Правила

1. `ns` инициализируется один раз, на старте программы.
2. Для каждого поля назови владельца записи и читателей. Передавай `ns` явным аргументом только разрешённым действиям. Режимы дочерних автоматов и временные данные оставляй в локальном кадре.
3. Чистые функции (pure functions), работающие только со своими аргументами,
   не должны взаимодействовать с `ns`.
4. Изменения `ns` должны быть явными и предсказуемыми — никаких скрытых
   побочных эффектов внутри случайных функций.

## Примеры

JS:

```js
const ns = { user: null, cart: [], status: 'idle' };

function setUser(ns, user) {
  ns.user = user;
}
```

PHP:

```php
$ns = ['user' => null, 'cart' => [], 'status' => 'idle'];

function setUser(array &$ns, ?array $user): void {
    $ns['user'] = $user;
}
```

Python:

```python
ns = {"user": None, "cart": [], "status": "idle"}

def set_user(ns, user):
    ns["user"] = user
```

## Примечания

- `null` допустим в состоянии `ns` как маркер «ещё не установлено» — это состояние, а не возвращаемое значение. В чистых функциях (см. скилл `pure-functions`) `null` запрещён; используйте типизированные пустые значения (`''`, `0`, `[]`, `false`). У ошибки есть собственный контракт. В PHP-примере RWD отсутствие ошибки обозначено `null`, в профиле JS используется `false`.
- В этом проекте рекомендуемый способ мутаций общего `ns` — конвейер RWD (см. скилл `rwd-chain`): цепочка шагов с профилированием и остановкой по ошибке.

## Before / After: scattered state → unified ns

### Before — state scattered across globals

```javascript
let currentUser = null;
let cartItems = [];
let appStatus = 'idle';
let lastError = null;

function login(user) {
  currentUser = user;
  appStatus = 'logged_in';
}

function addToCart(item) {
  cartItems.push(item);
}

function checkout() {
  if (!currentUser) { lastError = 'not logged in'; return false; }
  if (cartItems.length === 0) { lastError = 'empty cart'; return false; }
  // ... process ...
  return true;
}
```

### After — single `ns` object

```javascript
const ns = {
  user: null,
  cart: [],
  status: 'idle',
  error: null,
};

function setUser(ns, user) {
  ns.user = user;
  ns.status = 'logged_in';
}

function addToCart(ns, item) {
  ns.cart.push(item);
}

function checkout(ns) {
  if (!ns.user) { ns.error = 'not logged in'; return false; }
  if (ns.cart.length === 0) { ns.error = 'empty cart'; return false; }
  // ... process ...
  return true;
}
```
