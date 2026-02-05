#!/bin/bash
# Скрипт для пуша проекта на GitHub
# Запуск: bash push_to_github.sh

set -e

REPO_URL="git@github.com:shimtuuu/scedulebot.git"
EMAIL="sshalmiev@yandex.ru"
NAME="shimtuuu"

echo "=== Настройка GitHub для проекта ==="
echo ""

# Проверяем наличие SSH ключа
if [ ! -f ~/.ssh/id_ed25519.pub ]; then
    echo "1. Создаём SSH ключ..."
    ssh-keygen -t ed25519 -C "$EMAIL" -f ~/.ssh/id_ed25519 -N ""
    echo ""
    echo "✅ SSH ключ создан!"
    echo ""
else
    echo "1. SSH ключ уже существует"
fi

# Показываем публичный ключ
echo "2. Ваш публичный ключ (скопируйте ВЕСЬ текст ниже):"
echo "=========================================="
cat ~/.ssh/id_ed25519.pub
echo ""
echo "=========================================="
echo ""

# Инструкция
echo "3. ДЕЙСТВИЯ В РУЧНУЮ:"
echo "   a) Откройте: https://github.com/settings/keys"
echo "   b) Нажмите 'New SSH key'"
echo "   c) Вставьте скопированный ключ выше"
echo "   d) Нажмите 'Add SSH key'"
echo ""
read -p "После добавления ключа в GitHub, нажмите ENTER для продолжения..."
echo ""

# Проверяем подключение к GitHub
echo "4. Проверка подключения к GitHub..."
if ssh -T -o StrictHostKeyChecking=no git@github.com 2>&1 | grep -q "successfully authenticated\|Hi shimtuuu"; then
    echo "✅ Подключение к GitHub успешно!"
else
    echo "❌ Ошибка подключения. Проверьте, что ключ добавлен в GitHub"
    exit 1
fi
echo ""

# Настройка git
echo "5. Настройка git..."
git config --global user.email "$EMAIL"
git config --global user.name "$NAME"
echo "✅ Git настроен"
echo ""

# Инициализация репозитория
echo "6. Инициализация репозитория..."
if [ ! -d .git ]; then
    git init
fi

# Удаляем Python 3.6 файлы если есть (оставляем оригинал)
rm -f bot_py36.py requirements-py36.txt PYTHON36.md
rm -f app/*_py36.py 2>/dev/null || true

git add .
git commit -m "Initial commit" || echo "Нечего коммитить (возможно уже закоммичено)"
echo ""

# Добавляем remote
echo "7. Настройка remote..."
git remote remove origin 2>/dev/null || true
git remote add origin $REPO_URL
echo "✅ Remote добавлен"
echo ""

# Пуш
echo "8. Пуш на GitHub..."
git branch -M main
git push -u origin main --force
echo ""

echo "=== ✅ ГОТОВО! ==="
echo ""
echo "Репозиторий: https://github.com/shimtuuu/scedulebot"
echo ""
echo "Для включения GitHub Pages:"
echo "1. Откройте: https://github.com/shimtuuu/scedulebot/settings/pages"
echo "2. Source → Deploy from a branch"
echo "3. Выберите: Branch: main, Folder: / (root)"
echo "4. Нажмите Save"
echo ""
echo "Сайт будет доступен через несколько минут по адресу:"
echo "https://shimtuuu.github.io/scedulebot/"
