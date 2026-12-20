// English by default. The game writes Russian, this file translates what appears on the screen,
// so the server, the saved journal and the game code stay the same in both languages.
(()=>{
 const key='veilfall.lang';let lang='en';try{lang=localStorage.getItem(key)||'en'}catch{}
 document.documentElement.lang=lang;
 const words=`Обычный|Common
Необычный|Uncommon
Редкий|Rare
Эпический|Epic
Мифический|Mythic
Легендарный|Legendary
Ультра|Ultra
Нереальный|Unreal
Вожак|Leader
Лесной слизень|Forest Slime
Слизень|Slime
Заяц|Hare
Волк|Wolf
Кабан|Boar
Разбойник|Bandit
Медведь|Bear
Рыцарь|Knight
Дракон|Dragon
Инейный волк|Frost Wolf
Страж акведука|Aqueduct Guard
Болотный зверь|Bog Beast
Звёздный страж|Star Warden
Змей Завесы|Veil Wyrm
Лесная опушка|Forest Edge
Глухая чаща|Deep Thicket
Волчий склон|Wolf Slope
Кабаний кряж|Boar Ridge
Горный тракт|Mountain Road
Медвежий утёс|Bear Cliff
Замковые ворота|Castle Gate
Чёрная цитадель|Black Citadel
Лавовый разлом|Lava Rift
Пасть вулкана|Volcano Maw
Ледяной перевал|Ice Pass
Погребённый акведук|Buried Aqueduct
Топь блуждающих огней|Will-o'-Wisp Mire
Лунная обсерватория|Moon Observatory
Сердце Завесы|Heart of the Veil
Клинок бури|Storm Blade
Башенный щит|Tower Shield
Парный кинжал|Twin Dagger
Шлем разведчика|Scout Helm
Левый наплечник|Left Pauldron
Правый наплечник|Right Pauldron
Кираса дозора|Watch Cuirass
Пояс странника|Wanderer's Belt
Поножи стража|Guard Greaves
Наколенники|Knee Guards
Левый сапог|Left Boot
Правый сапог|Right Boot
Руна остроты|Rune of Sharpness
Подвеска путника|Traveller's Pendant
Ястреб|Hawk
Гончая|Hound
Шлем|Helm
Кираса|Cuirass
Левое плечо|Left shoulder
Правое плечо|Right shoulder
Пояс|Belt
Поножи|Greaves
Оружие|Weapon
Вторая рука|Off hand
Чары|Charm
Подвеска|Pendant
Питомец|Pet
Добыча|Loot
ДОБЫЧА|LOOT
добыл|found
Победа|Victory
Победа!|Victory!
Поражение|Defeat
Возрождение|Revival
Возрождение отряда|The party revives
Охота началась|The hunt begins
Охота продолжается|The hunt goes on
Охота на паузе|The hunt is paused
Герой пал|Hero down
монет|coins
опыта|XP
Уровень|Level
Ур.|Lv.
затоши|zatoshi
Покупка|Bought
Продажа|Sold
Выставлено|Listed
Разбор|Salvaged
Улучшение|Upgraded
Надето|Equipped
Снято|Unequipped
Лот снят с продажи|Listing withdrawn
Новая зона|New zone
Новый бой|New fight
Комната создана|Room created
в группе|joined the party
покидает группу|left the party
Соло|Solo
Удар мечом|Sword strike
Удар кулаком|Punch
Круговой удар|Cleave
Двойной удар|Double strike
Щит поглотил|Shield absorbed
Контрудар|Counterattack
Кровотечение|Bleeding
Ожог|Burn
2 хода|2 turns
повержен|slain
враг повержен|enemy slain
броня|armor
Блок|Block
Войдите в игру|Please sign in
Сохранение не найдено на этом сервере|No save found on this server
Введите ник|Enter a name
Ник от 2 до 18 знаков. Буквы, цифры, пробел, дефис или подчёркивание|A name has 2 to 18 characters: letters, digits, spaces, hyphens or underscores
Ник уже занят|This name is taken
Не более 5 новых героев за 10 минут|Too many new heroes from this address. Try again in 10 minutes
Ожидается положительное целое число|Enter a positive whole number
Предмет не найден|Item not found
Этот предмет уже выставлен на рынке|This item is already on the market
Лот уже недоступен|This listing is no longer available
Собственный лот купить нельзя|You cannot buy your own listing
Лот недоступен|This listing is not available
Цена лота недействительна|The price of this listing is not valid
Цена отличается от цены лота|The price differs from the listing
Недостаточно средств Zcash Testnet|Not enough Zcash testnet funds
Вы уже играете соло|You are already playing solo
Неверный запрос|Invalid request
Сначала снимите предмет|Unequip the item first
На рынке продаются предметы от редкого и выше|The market takes rare items and better
Можно выставить не более 10 лотов|You can list up to 10 items
Минимальная цена|Minimum price
Улучшено до максимума|Already at the maximum
Недостаточно монет|Not enough coins
Вы уже в группе|You are already in a party
Сначала выйдите из своей группы|Leave your party first
В группе уже три героя|This party already has three heroes
Сначала откройте зону этой группы|Unlock this party's zone first
Не найдено|Not found
Неверный размер запроса|Invalid request size
Неверный формат команды|Invalid command format
Неверный JSON|Invalid JSON
Разобрать можно только обычный или необычный предмет|Only common and uncommon items can be salvaged
Ваш лот не найден|Your listing was not found
Предмет уже надет|Already equipped
Предмет уже снят|Already unequipped
Введите код комнаты|Enter a room code
Комната не найдена или вы уже в ней|Room not found, or you are already in it
Управлять охотой может только лидер|Only the party leader controls the hunt
Неверное состояние охоты|Invalid hunt state
Все участники должны открыть эту зону|Every member has to unlock this zone
Ошибка сервера|Server error
Неизвестное действие|Unknown action
Лот недоступен или сумма отличается. Платёж зачислен на баланс.|The listing is gone or the amount differs. The payment is on your balance.
Бой|Battle
Инвентарь|Inventory
Рынок|Market
Рейтинг|Ranking
Щит|Shield
щит|shield
100% урона первой цели и 70% остальным.|100% damage to the first target and 70% to the others.
Поглощает до трети максимального здоровья. Остаток щита переносится между боями, заряд возвращается после возрождения.|Absorbs up to one third of your maximum health. Remaining shield carries between fights, and recharges after a revive.
После удара врага наносит в ответ 60% атаки, если герой выжил.|Strikes back with 60% of your attack after an enemy hit, if the hero survives.
Закрыть|Close
Сервер недоступен|The server is not available
Нет связи|No connection
ТЕСТ · Условный баланс, без Zcash. Предмет за каждую победу. Данные временные.|TEST · Pretend balance, no Zcash. An item for every win. Data is temporary.
Монеты для улучшений|Coins for upgrades
Выключить звук|Mute
Включить звук|Sound on
Настройки|Settings
В сети|Online
Здесь появятся первые находки игроков сервера|The first finds on this server will appear here
Зона|Zone
ЗОНА|ZONE
Создай героя|Create a hero
Добычу в каждом сундуке решает будущий блок Zcash Testnet, а не наш сервер. Проверить может любой.|A future Zcash testnet block decides the loot in every chest, not our server. Anyone can check it.
Победи, дождись блока Zcash, открой сундук, проверь результат|Win a fight, wait for a Zcash block, open the chest, check the result
Автобой продолжится, даже когда ты закроешь игру.|The hunt goes on even after you close the game.
Имя героя|Hero name
Начать бой|Start the hunt
Уже играл на другом устройстве?|Played on another device?
Войти по ключу|Sign in with a key
Открыта зона|Unlocked zone
В рюкзаке новый предмет|A new item is in your bag
Низкая|Easy
Равный|Even
Опасный|Dangerous
Неизвестно|Unknown
Броня|Armor
Урон|Damage
Развернуть арену|Expand the arena
Журнал боя|Battle log
Шансы добычи|Loot odds
Отряд|Party
Пауза|Pause
Продолжить|Resume
Автобой|Auto battle
Бой №|Fight #
Раунд|Round
Расчёт боёв|Catching up
Ваш ход|Your turn
Ход|Turn
Все|All
Итоги|Results
Здесь появится результат первого боя.|The result of your first fight will appear here.
Прогресс героя|Hero progress
Профиль|Profile
Победы|Wins
Поражения|Losses
В бою|In battle
с|s
На рынке|Listed
Сила|Power
Меч|Sword
Кулаки|Fists
Рюкзак|Bag
Все вещи|All items
Нет подходящих вещей|No matching items
Рюкзак пуст|Your bag is empty
Ястреб и пёс встречаются с третьей зоны.|The hawk and the hound appear from zone 3.
Побеждай на арене или покупай вещи на рынке. Предметы выпадают редко.|Win fights or buy items on the market. The first chest always holds an item.
Атака|Attack
Здоровье|Health
В скобках указано изменение при замене. Сейчас в слоте|Brackets show the change if you swap. Now in this slot:
ничего нет|nothing
Проверить, какой блок создал предмет|Check which block made this item
Базовая цена|Base price
Снять с рынка|Withdraw
Снять|Unequip
Надеть лучшее|Equip Best
Обновлено слотов:|Slots updated:
Лучшие вещи уже надеты|Your best gear is already equipped
Надеть|Equip
Улучшить|Upgrade
Макс. уровень|Max level
Продать|Sell
Разобрать|Salvage
Разобрано на монеты|Salvaged for coins
Все лоты|All listings
Мои лоты|My listings
Лотов пока нет|No listings yet
Выставь добычу из рюкзака по базовой цене или дороже.|List loot from your bag at the base price or higher.
В инвентарь|To inventory
Имена сторон скрыты в окне сделки. Монеты за бои тратятся только на улучшения.|Trades do not show names. Battle coins only pay for upgrades.
Демо без сети. Баланс условный.|Demo without the network. The balance is pretend.
Эта копия игры не принимает платежи.|This copy of the game does not take payments.
Кошелёк подключён.|Wallet connected.
Нет связи с кошельком.|The wallet is not responding.
Лот уже снят|This listing is already gone
Цена|Price
На балансе|Balance
Купить с баланса|Buy from balance
Из кошелька|Pay from a wallet
Тестовый баланс|Test balance
Эти числа нужны для проверки сделок. Транзакций в сети нет.|These numbers are for trying trades. There are no transactions on the network.
Баланс учитывается на сервере. Вывода нет. Только тестовые средства.|The game server keeps this balance. There are no withdrawals. Test funds only.
Оплата лота №|Pay for listing #
Пополнение|Top up
Нужно подтверждений в сети —|Network confirmations needed:
Сохрани memo без изменений.|Keep the memo unchanged.
Лот не резервируется. Если его уже купили или сумма отличается, платёж останется на балансе.|The listing is not reserved. If it is gone or the amount differs, the payment stays on your balance.
Открыть кошелёк|Open wallet
Адрес получателя|Recipient address
Копировать ссылку|Copy link
Как проходит покупка|How a purchase works
Как проходит оплата|How payment works
Игрок платит защищённым переводом с номером лота в memo. Сервер видит платёж ключом просмотра и выдаёт предмет. Потратить деньги этим ключом нельзя.|The player sends a shielded payment with the listing number in the memo. The server sees it with a viewing key and delivers the item. That key cannot spend the money.
Открыть настоящую покупку|Open a real purchase
Так она выглядит для всех: комиссия и два защищённых действия. Не видно, кто заплатил, сколько и за что.|This is all anyone can see: a fee and two shielded actions. Not who paid, how much or for what.
Чтобы принимать платежи, владелец сервера подключает тестовый кошелёк. Шаги описаны в README.|To take payments, the server owner connects a test wallet. The README has the steps.
Ждём платёж|Waiting for the payment
Платёж виден в сети|The payment is on the network
подтверждений|confirmations
из|of
Время в бою|Time in battle
Открыто сундуков|Chests opened
Сила героя|Hero power
вы|you
Тестовый режим|Test mode
Выпадает один обычный предмет за каждую победу. На основном сервере шансы другие.|One common item drops for every win. The main server has different odds.
Шансы за победу|Odds per win
Все зоны|All zones
Без предмета|No item
Одна независимая попытка для каждого героя. В первом сундуке предмет есть всегда.|One independent roll for each hero, decided by the block of the chest. The first chest always holds an item.
Питомец входит в эти шансы. Вероятность за победу|Pets are part of these odds. Chance per win:
Питомцы встречаются с третьей зоны.|Pets appear from zone 3.
Выбор локации|Choose a location
Номер зоны равен минимальному уровню каждого участника.|The zone number is the minimum level for every member.
При переходе начнётся новый бой.|Moving starts a new fight.
Зону выбирает лидер.|The leader chooses the zone.
Шансы|Odds
лидер|leader
До трёх игроков. Лидер выбирает локацию и управляет паузой. У каждого своя добыча.|Up to three players. The leader picks the location and controls the pause. Everyone gets their own loot.
Скопировать код|Copy code
При выходе ты вернёшься в одиночный режим на паузе.|If you leave, you return to solo play, paused.
Покинуть отряд|Leave party
Создать комнату|Create a room
Или войди по коду друга на этом сервере|Or join a friend on this server with a code
Код комнаты|Room code
Войти|Join
Уменьшить движение|Reduce motion
Вкл.|On
Выкл.|Off
Останавливает бегущую строку и эффекты боя. Ленту можно открыть нажатием на «Добыча».|Stops the ticker and battle effects. Click “Loot” to open the feed.
Ключ входа|Sign-in key
Сохрани ключ перед удалением данных браузера или сменой устройства.|Save this key before you clear browser data or change devices.
Независимый прототип для Zcash. Игровые монеты не конвертируются в tZEC.|An independent Zcash prototype. Game coins cannot be converted to tZEC.
Выдели текст вручную|Select the text by hand
Скопировано|Copied
Последняя добыча|Latest loot
На сервере пока нет находок.|Nothing has been found on this server yet.
Личный ключ|Personal key
Сохрани ключ входа|Save your sign-in key
Браузер может забыть вход после очистки данных, в режиме инкогнито или на другом устройстве. Без ключа доступ к герою не восстановить.|Your browser can forget your sign-in if you clear its data, play in private mode, or switch devices. Without the key, you cannot recover your hero.
После создания героя скопируй ключ входа и сохрани его отдельно.|After creating your hero, copy your sign-in key and save it somewhere safe.
Ключ даёт полный доступ к герою. Никому его не передавай.|This key gives full access to your hero. Do not share it.
Копировать|Copy
Предмет в рюкзаке|The item is in your bag
Сундук не найден|Chest not found
Сундук уже открыт|This chest is already open
Сундук ещё не готов|This chest is not ready yet
Лот снят|Listing withdrawn
Улучшено|Upgraded
Выбери вещь|Choose an item
В рюкзаке нет редких вещей для продажи. Надетый предмет сначала сними.|There are no rare items to sell in your bag. Unequip an item before you sell it.
Минимум|Minimum
Укажи целую цену в затоши.|Enter a whole price in zatoshi.
Цена в затоши|Price in zatoshi
Выставить|List
Лот выставлен|Listed
Загрузка героя…|Loading your hero…
Арена|Arena
Меню игры|Game menu
Сезон Build Weekend: ускоренный прогресс|Build Weekend season: faster progress`;
 const dictionary=new Map(words.split('\n').map(line=>line.split('|')));
 const escaped=s=>s.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
 const any=new RegExp('(?<![А-Яа-яЁё])(?:'+[...dictionary.keys()].sort((a,b)=>b.length-a.length).map(escaped).join('|')+')(?![А-Яа-яЁё])','g');
 const t=text=>/[А-Яа-яЁё]/.test(text)?text.replace(any,found=>dictionary.get(found)).replace(/«/g,'“').replace(/»/g,'”'):text;
 const attributes=['title','aria-label','placeholder','alt'];
 function node(n){
  if(n.nodeType===3){const to=t(n.data);if(to!==n.data)n.data=to;return}
  if(n.nodeType!==1||n.tagName==='SCRIPT'||n.tagName==='STYLE')return;
  for(const a of attributes)if(n.hasAttribute(a)){const was=n.getAttribute(a),to=t(was);if(to!==was)n.setAttribute(a,to)}
  for(const child of n.childNodes)node(child)
 }
 if(lang==='en')new MutationObserver(list=>{for(const m of list){if(m.type==='childList')m.addedNodes.forEach(node);else if(m.type==='characterData')node(m.target);else node(m.target)}})
  .observe(document.documentElement,{childList:true,subtree:true,characterData:true,attributes:true,attributeFilter:attributes});
 function button(){
  if(lang==='en')node(document.documentElement);
  const b=document.createElement('button');b.type='button';b.id='lang';b.textContent=lang==='en'?'RU':'EN';b.lang=lang==='en'?'ru':'en';
  b.setAttribute('aria-label',lang==='en'?'Switch to Russian':'Switch to English');
  b.addEventListener('click',()=>{try{localStorage.setItem(key,lang==='en'?'ru':'en')}catch{}location.reload()});
  document.querySelector('header .top').append(b)
 }
 document.readyState==='loading'?document.addEventListener('DOMContentLoaded',button):button();
 globalThis.I18n={t,lang}
})();
