# Проектная работа Mesto

Сервис Mesto: карточки мест с лайками и удалением, редактирование профиля и аватара.
В этой части добавлены сборка проекта на Vite и валидация всех форм.

## Структура

- `index.html` — разметка страницы и модальных окон;
- `src/pages`, `src/blocks`, `src/vendor` — стили по БЭМ;
- `src/scripts/index.js` — точка входа: DOM-элементы, обработчики, вызовы модулей;
- `src/scripts/cards.js` — предустановленные карточки;
- `src/scripts/components/card.js` — создание, лайк и удаление карточки;
- `src/scripts/components/modal.js` — открытие и закрытие модальных окон;
- `src/scripts/components/validation.js` — универсальная валидация форм.

## Запуск

Нужен Node.js версии 20.19 или выше.

```
npm install
npm run dev     # dev-сервер, страница откроется в браузере
npm run build   # сборка в папку dist
```
