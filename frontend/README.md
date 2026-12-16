# Интерфейс КонсферБек

Редактор на Vue 3 и TypeScript. Инструкция по установке Python, настройке Ollama и запуску API находится в [основном README](../README.md).

Выполните в PowerShell из папки `frontend` с установленным Node.js 24.12 или новее.

```powershell
npm.cmd ci
npm.cmd run dev
```

Откройте [редактор](http://127.0.0.1:5173/). Vite передаёт запросы `/api` на `http://127.0.0.1:8000`. Для другого сервера можно задать `VITE_API_BASE` с полным путём до `/api/v1`.

- `npm.cmd test` проверяет применение выбранных правок.
- `npm.cmd run lint:check` проверяет код без автоматических изменений.
- `npm.cmd run type-check` проверяет типы.
- `npm.cmd run build` проверяет типы и собирает приложение в `dist/`.
