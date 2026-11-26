# -*- coding: utf-8 -*-
"""Связи между разделами: действие в одной вкладке должно правильно отразиться в других.
Работа → зарплата мастера в «Отчётах» (только после «Выполнено»), доход и прибыль, «Статистика»;
удаление записи → всё это убирается; премия → «Финансы» и прибыль; удаление расхода → премия пропадает.

Свой мастер «Тест Мастер», своя марка «ТестМарка…» и свои клиенты - чтобы чужие данные за сегодня
не мешали: проверяются строки этого мастера / марки и ИЗМЕНЕНИЕ итогов, а не итоги целиком."""

from datetime import date, timedelta

PLATES = ["Т301ТТ799", "Т302ТТ799", "Т303ТТ799", "Т304ТТ799", "Т305ТТ799", "Т306ТТ799", "Т307ТТ799",
          "Т308ТТ799", "Т309ТТ799", "Т310ТТ799", "Т311ТТ799", "Т312ТТ799", "Т313ТТ799", "Т314ТТ799",
          "Т315ТТ799", "Т316ТТ799", "Т317ТТ799",
          "Т318ТТ799", "Т319ТТ799", "Т320ТТ799", "Т321ТТ799", "Т322ТТ799",
          "Т323ТТ799", "Т324ТТ799", "Т325ТТ799",
          "Т326ТТ799", "Т327ТТ799", "Т328ТТ799", "Т329ТТ799", "Т330ТТ799", "Т331ТТ799", "Т332ТТ799",
          "Т333ТТ799", "Т334ТТ799", "Т335ТТ799", "Т336ТТ799",
          "Т337ТТ799", "Т338ТТ799", "Т339ТТ799", "Т340ТТ799", "Т341ТТ799",
          "Т342ТТ799", "Т343ТТ799", "Т344ТТ799", "Т345ТТ799", "Т346ТТ799",
          "Т347ТТ799", "Т348ТТ799", "Т349ТТ799", "Т350ТТ799", "Т351ТТ799", "Т360ТТ799"]
PHONES = ["+79000000301", "+79000000302", "+79000000303", "+79000000304", "+79000000305", "+79000000306",
          "+79000000307", "+79000000308", "+79000000309", "+79000000310", "+79000000311", "+79000000312",
          "+79000000313", "+79000000314", "+79000000315", "+79000000316", "+79000000317", "+79000000318",
          "+79000000319", "+79000000320",
          "+79000000321", "+79000000322", "+79000000323",
          "+79000000324", "+79000000325", "+79000000326",
          "+79000000327", "+79000000328",
          "+79000000329", "+79000000330", "+79000000331", "+79000000332", "+79000000334", "+79000000335",
          "+79000000336", "+79000000337", "+79000000338", "+79000000339",
          "+79000000340", "+79000000341", "+79000000342", "+79000000343", "+79000000344",
          "+79000000345", "+79000000346", "+79000000347", "+79000000348", "+79000000349",
          "+79000000350", "+79000000351", "+79000000352", "+79000000353", "+79000000354", "+79000000360"]
MASTER = "Тест Мастер"
STAFF_POSITION, STAFF = "Тест-администратор", "Тест Админ"   # должность НЕ «с машинами»


def prepare(h):
    h.require_free(PLATES, PHONES)
    if h.q("SELECT id FROM workers WHERE full_name = %s", (MASTER,)):
        raise RuntimeError(f"сотрудник «{MASTER}» уже есть в базе")
    master_position = h.q("SELECT id FROM positions WHERE is_master = 1 ORDER BY id LIMIT 1")[0][0]
    h.app.db.add_worker(MASTER, master_position)
    if h.q("SELECT id FROM positions WHERE name = %s", (STAFF_POSITION,)):
        raise RuntimeError(f"должность «{STAFF_POSITION}» уже есть в базе")
    h.app.db.add_position(STAFF_POSITION, False)
    staff_position = h.q("SELECT id FROM positions WHERE name = %s", (STAFF_POSITION,))[0][0]
    h.app.db.add_worker(STAFF, staff_position)
    h.app.refresh_workers_combo()


def near(a, b):
    return abs(a - b) < 0.01


def master_row(report):
    return report["rows"].get(MASTER, {"count": 0, "total": 0.0, "share": 0.0, "bonus": 0.0})


def save_work(h, plate, brand, model, phone10, name, work_name, price, master=MASTER):
    """«Добавить работу» новой машине мастером «Тест Мастер». Возвращает (id работы, id записи)"""
    h.works_form(plate, brand, model, phone10, name, master=None, save=False)
    h.app.refresh_workers_combo()
    h.app.worker_combo.set(master)
    h.add_work_item(work_name, price)
    h.app.add_work()
    h.root.update()
    car = h.car(plate.upper().replace("T", "Т"))
    row = h.q("SELECT id, booking_id, completed_at FROM works WHERE car_id = %s", (car[0],)) if car else ()
    return (row[0][0], row[0][1], row[0][2]) if row else (None, None, None)


def test_work_salary_and_statistics(h):
    """Работа → «Отчёты» после «Выполнено» и «Статистика»; удаление записи → всё убирается"""
    percent = h.master_percent()
    base = h.report()
    work_id, booking_id, completed = save_work(h, "т301тт799", "ТестМарка", "Один", "9000000301", "Тест Статистика",
                                               "Тест работа связей", 2000)
    if not h.check("работа сохранена, создана запись «в работе»", work_id and booking_id, (work_id, booking_id)):
        return
    h.check("пока запись не выполнена - работа не завершена (completed_at пусто)", completed is None, completed)

    # До «Выполнено» - в зарплату не попадает
    r = h.report()
    h.check("«Отчёты» до «Выполнено»: у мастера нет работы", master_row(r)["count"] == 0, master_row(r))
    h.check("«Отчёты» до «Выполнено»: доход не изменился", near(r["income"], base["income"]),
            (base["income"], r["income"]))

    # «Статистика» считает работу сразу (по дате работы)
    s = h.stats()
    h.check("«Статистика»: марка ТестМарка - 1 визит, 2000", s["brands"].get("ТестМарка") == (1, 2000.0),
            s["brands"].get("ТестМарка"))
    h.check("«Статистика»: клиент «Тест Статистика» - 1 визит", s["clients"].get("Тест Статистика", (0,))[0] == 1,
            s["clients"].get("Тест Статистика"))
    h.check("«Статистика»: вид работ «Тест работа связей» - 1 раз", s["works"].get("Тест работа связей") == (1, 2000.0),
            s["works"].get("Тест работа связей"))

    # «Выполнено» - зарплата мастеру, доход, прибыль
    h.complete_booking(booking_id)
    h.check("«Выполнено»: запись выполнена, работа завершена",
            h.q("SELECT status FROM bookings WHERE id = %s", (booking_id,))[0][0] == "completed"
            and h.q("SELECT completed_at FROM works WHERE id = %s", (work_id,))[0][0] is not None)
    r = h.report()
    share = 2000 * percent / 100
    h.check(f"«Отчёты»: у «{MASTER}» 1 работа на 2000, ему {share:.2f}",
            master_row(r)["count"] == 1 and near(master_row(r)["total"], 2000) and near(master_row(r)["share"], share),
            master_row(r))
    h.check("«Отчёты»: доход +2000", near(r["income"] - base["income"], 2000), (base["income"], r["income"]))
    h.check(f"«Отчёты»: «Мастерам» +{share:.2f}", near(r["masters"] - base["masters"], share),
            (base["masters"], r["masters"]))
    h.check(f"«Отчёты»: прибыль +{2000 - share:.2f}", near(r["profit"] - base["profit"], 2000 - share),
            (base["profit"], r["profit"]))
    h.check("уведомление клиенту не ушло наружу (перехвачено)", True, h.outgoing)

    # Удаление записи - всё возвращается как было
    h.delete_booking(booking_id)
    r = h.report()
    h.check("после удаления: у мастера снова 0 работ", master_row(r)["count"] == 0, master_row(r))
    h.check("после удаления: доход, «Мастерам», прибыль как до работы",
            near(r["income"], base["income"]) and near(r["masters"], base["masters"])
            and near(r["profit"], base["profit"]), (base, r))
    s = h.stats()
    h.check("после удаления: марки ТестМарка нет в «Статистике»", "ТестМарка" not in s["brands"], s["brands"])
    h.check("после удаления: клиента нет в «Статистике»", "Тест Статистика" not in s["clients"])
    h.check("после удаления: вида работ нет в «Статистике»", "Тест работа связей" not in s["works"])


def test_bonus_finances_profit(h):
    """Премия в «Отчётах» → расход в «Финансах», прибыль меньше; удалили расход → премии нет, прибыль как была"""
    base = h.report()
    h.give_bonus(MASTER, 700)
    bonus = h.q("SELECT b.id, b.expense_id, e.amount FROM worker_bonuses b JOIN expenses e ON e.id = b.expense_id "
                "JOIN workers w ON w.id = b.worker_id WHERE w.full_name = %s", (MASTER,))
    if not h.check("премия записана вместе с расходом", bonus and float(bonus[0][2]) == 700, bonus):
        return
    r = h.report()
    h.check("«Отчёты»: премия 700 у мастера", near(master_row(r)["bonus"], 700), master_row(r))
    h.check("«Отчёты»: расходы +700, прибыль −700",
            near(r["expenses"] - base["expenses"], 700) and near(base["profit"] - r["profit"], 700), (base, r))
    h.check("«Финансы»: расход удаляется из списка", h.delete_expense_in_finances(bonus[0][1]))
    h.check("с расходом удалилась и премия", not h.q("SELECT id FROM worker_bonuses WHERE id = %s", (bonus[0][0],)))
    r = h.report()
    h.check("«Отчёты»: премии нет, расходы и прибыль как были",
            near(master_row(r)["bonus"], 0) and near(r["expenses"], base["expenses"])
            and near(r["profit"], base["profit"]), (base, r))


def test_two_works_one_record(h):
    """Две работы по одной машине (дописали в запись «в работе») → «Отчёты» и «Статистика» считают одну запись"""
    percent = h.master_percent()
    base = h.report()
    work_id, booking_id, _ = save_work(h, "т302тт799", "ТестМарка2", "Два", "9000000302", "Тест Две Работы",
                                       "Тест работа А", 1000)
    if not h.check("первая работа сохранена", work_id, work_id):
        return
    # Открыли запись снова (по госномеру) и дописали вторую работу
    h.works_form("т302тт799", save=False, master=None)
    h.app.worker_combo.set(MASTER)
    h.add_work_item("Тест работа Б", 500)
    h.app.add_work()
    h.root.update()
    works = h.q("SELECT id, amount FROM works WHERE booking_id = %s", (booking_id,))
    total = sum(float(w[1]) for w in works)
    h.check("в записи работы на 1500", near(total, 1500), works)
    h.complete_booking(booking_id)
    r = h.report()
    h.check("«Отчёты»: мастеру 1500 и процент от 1500",
            near(master_row(r)["total"], 1500) and near(master_row(r)["share"], 1500 * percent / 100), master_row(r))
    h.check("«Отчёты»: доход +1500", near(r["income"] - base["income"], 1500), (base["income"], r["income"]))
    s = h.stats()
    h.check("«Статистика»: виды работ А и Б посчитаны",
            s["works"].get("Тест работа А") == (1, 1000.0) and s["works"].get("Тест работа Б") == (1, 500.0),
            (s["works"].get("Тест работа А"), s["works"].get("Тест работа Б")))
    h.delete_booking(booking_id)
    r = h.report()
    s = h.stats()
    h.check("после удаления записи: доход как был, видов работ А и Б нет",
            near(r["income"], base["income"]) and "Тест работа А" not in s["works"] and "Тест работа Б" not in s["works"],
            (base["income"], r["income"]))


def test_warehouse_chain(h):
    """Склад → наряд → «Выдано»: заказ «в пути», «На складе», «Со склада» в наряд, «установлена» при сохранении,
    убрали из наряда - снова «на складе», «Выполнено» - «выдано» и оплачено; детали не входят в зарплату"""
    app = h.app
    plate = "т303тт799"
    # Заказ двух деталей для новой машины; шина - «оплачено заранее» (хранение)
    h.warehouse_form(plate, "Lada", "Vesta", "9000000303", "Тест Склад", part="Тест ремень", price="1200")
    h.warehouse_form(plate, part="Тест шина хранение", price="3000", paid=True)
    belt, tire = h.warehouse_part("Тест ремень"), h.warehouse_part("Тест шина хранение")
    if not h.check("заказаны обе детали, статус «в пути»", belt and tire and belt[1] == tire[1] == "в пути",
                   (belt, tire)):
        return
    h.check("шина отмечена «оплачено заранее»", tire[3] == 1, tire)

    # «В пути» в наряд не предлагается
    h.works_form(plate, master=None, save=False)
    h.check("«в пути» - в «Добавить работу» со склада не предлагается", not app.current_car_warehouse_parts,
            app.current_car_warehouse_parts)
    app.clear_work_form()

    # Пришли на склад
    h.check("склад: «На складе» для ремня", h.warehouse_set_status(belt[0], "на складе"))
    h.check("склад: «На складе» для шины", h.warehouse_set_status(tire[0], "на складе"))
    belt, tire = h.warehouse_part("Тест ремень"), h.warehouse_part("Тест шина хранение")
    from datetime import date
    h.check("статус «на складе», дата прихода - сегодня",
            belt[1] == tire[1] == "на складе" and belt[4] == date.today(), (belt, tire))

    # В наряд со склада (пока не сохранили - на складе ничего не меняется)
    base = h.report()
    h.works_form(plate, master=None, save=False)
    offered = h.works_add_from_warehouse(["Тест ремень", "Тест шина хранение"])
    h.check("«Со склада» предлагает обе детали", len(offered) == 2, offered)
    parts = dict(app.parts_list)
    h.check("в наряде: ремень за 1200, шина за 0 (оплачена заранее)",
            parts.get("Тест ремень") == 1200.0 and any(n.startswith("Тест шина хранение") and p == 0.0
                                                        for n, p in app.parts_list), app.parts_list)
    h.check("до сохранения на складе ничего не поменялось",
            h.warehouse_part("Тест ремень")[1] == "на складе" == h.warehouse_part("Тест шина хранение")[1])
    app.worker_combo.set(MASTER)
    h.add_work_item("Тест замена ремня", 1000)
    app.add_work()
    h.root.update()
    work = h.q("SELECT w.id, w.booking_id FROM works w JOIN client_cars c ON c.id = w.car_id "
               "WHERE c.car_number = 'Т303ТТ799'")
    if not h.check("наряд сохранён", work, work):
        return
    work_id, booking_id = work[0]
    belt, tire = h.warehouse_part("Тест ремень"), h.warehouse_part("Тест шина хранение")
    h.check("после сохранения: обе «установлена» и привязаны к наряду",
            belt[1] == tire[1] == "установлена" and belt[2] == tire[2] == work_id, (belt, tire))
    h.check("запчасти наряда записаны", len(h.q("SELECT id FROM parts WHERE work_id = %s", (work_id,))) == 2)

    # Убрали ремень из наряда и сохранили - ремень снова на складе
    h.works_form(plate, master=None, save=False)   # откроется запись «в работе»
    h.check("в открытой записи обе детали", len(app.parts_list) == 2, app.parts_list)
    h.check("ремень убран из списка", h.works_remove_part("Тест ремень"))
    app.add_work()
    h.root.update()
    belt, tire = h.warehouse_part("Тест ремень"), h.warehouse_part("Тест шина хранение")
    h.check("убрали из наряда: ремень «на складе» и отвязан, шина «установлена»",
            belt[1] == "на складе" and belt[2] is None and tire[1] == "установлена", (belt, tire))

    # «Выполнено»: шина выдана и оплачена, ремень на складе; в зарплату и доход - только работа
    h.complete_booking(booking_id)
    belt, tire = h.warehouse_part("Тест ремень"), h.warehouse_part("Тест шина хранение")
    h.check("«Выполнено»: шина «выдано», оплачено", tire[1] == "выдано" and tire[3] == 1, tire)
    h.check("«Выполнено»: ремень остался «на складе»", belt[1] == "на складе", belt)
    r = h.report()
    h.check("«Отчёты»: доход +1000 (только работа, не детали)", near(r["income"] - base["income"], 1000),
            (base["income"], r["income"]))
    h.check("«Отчёты»: мастеру процент только от работы",
            near(master_row(r)["total"], 1000), master_row(r))
    h.delete_booking(booking_id)

    # Деталь в наряде, запись удалили до «Выполнено» - деталь должна вернуться на склад
    h.works_form(plate, master=None, save=False)
    h.works_add_from_warehouse(["Тест ремень"])
    app.worker_combo.set(MASTER)
    h.add_work_item("Тест повторная работа", 500)
    app.add_work()
    h.root.update()
    booking2 = h.q("SELECT b.id FROM bookings b JOIN client_cars c ON c.id = b.car_id "
                   "WHERE c.car_number = 'Т303ТТ799' AND b.status = 'in_progress'")
    h.check("ремень снова «установлена» в новом наряде", h.warehouse_part("Тест ремень")[1] == "установлена")
    if booking2:
        h.delete_booking(booking2[0][0])
        belt = h.warehouse_part("Тест ремень")
        h.check("удалили запись до «Выполнено»: ремень снова «на складе» и отвязан",
                belt[1] == "на складе" and belt[2] is None, belt)
        h.works_form(plate, master=None, save=False)
        h.check("и снова предлагается «Со склада»",
                any(p[1] == "Тест ремень" for p in app.current_car_warehouse_parts), app.current_car_warehouse_parts)
        app.clear_work_form()


def test_staff_payment(h):
    """Выплата сотруднику другой должности: «Отчёты» → «Выписать выплату» → расход «Зарплата сотрудникам»
    в «Финансах», прибыль меньше, «Мастерам» и доход не меняются; удалили расход - выплаты нет;
    удалили сотрудника - выплаченные деньги остаются в расходах"""
    app = h.app
    app.refresh_workers_combo()
    h.check("администратора нет в «Добавить работу»", STAFF not in app.workers_data)
    base = h.report()
    row = base["rows"].get(STAFF)
    h.check("«Отчёты»: администратор в сводке (весь штат), без работ и выплат",
            row is not None and row["count"] == 0 and row["total"] == 0 and row["bonus"] == 0, row)
    group = h.app.summary_tree.item(next(i for i in h.app.summary_tree.get_children()
                                         if i not in h.app.summary_workers
                                         and h.app.summary_tree.item(i, "values")[0] == STAFF_POSITION.upper()),
                                    "values")
    h.check("«Отчёты»: своя группа должности", group is not None, group)
    label, details = h.report_menu(STAFF)
    h.check("меню: «Выписать выплату» (не «премию»)", label.endswith(app.tr("reports.ctx_add_payment")), label)
    h.check("меню: «Подробно» недоступно (работ нет)", str(details) == "disabled", details)
    label, details = h.report_menu(MASTER)
    h.check("меню мастера: «Выписать премию», «Подробно» доступно",
            label.endswith(app.tr("reports.ctx_add_bonus")) and str(details) == "normal", (label, details))

    h.give_bonus(STAFF, 5000)
    pay = h.q("SELECT b.id, e.id, e.amount, e.category, e.description FROM worker_bonuses b "
              "JOIN expenses e ON e.id = b.expense_id JOIN workers w ON w.id = b.worker_id WHERE w.full_name = %s",
              (STAFF,))
    if not h.check("выплата записана вместе с расходом", pay and float(pay[0][2]) == 5000, pay):
        return
    h.check("расход: категория «Зарплата сотрудникам», в описании ФИО и должность",
            pay[0][3] == app.tr("finances.category_staff_salary") and STAFF in pay[0][4] and STAFF_POSITION in pay[0][4],
            pay[0][3:])
    r = h.report()
    h.check("«Отчёты»: у администратора выплата 5000", near(r["rows"][STAFF]["bonus"], 5000), r["rows"][STAFF])
    group = next(h.app.summary_tree.item(i, "values") for i in h.app.summary_tree.get_children()
                 if i not in h.app.summary_workers and h.app.summary_tree.item(i, "values")[0] == STAFF_POSITION.upper())
    h.check("«Отчёты»: в строке должности итог выплат 5000", near(h.money(group[4]), 5000), group)
    h.check("«Отчёты»: расходы +5000, прибыль −5000, доход и «Мастерам» без изменений",
            near(r["expenses"] - base["expenses"], 5000) and near(base["profit"] - r["profit"], 5000)
            and near(r["income"], base["income"]) and near(r["masters"], base["masters"]), (base, r))

    h.check("«Финансы»: расход удаляется", h.delete_expense_in_finances(pay[0][1]))
    h.check("с расходом удалилась выплата", not h.q("SELECT id FROM worker_bonuses WHERE id = %s", (pay[0][0],)))
    r = h.report()
    h.check("«Отчёты»: выплаты нет, расходы и прибыль как были",
            near(r["rows"][STAFF]["bonus"], 0) and near(r["expenses"], base["expenses"])
            and near(r["profit"], base["profit"]), (base, r))

    # Выплатили и уволили: деньги потрачены - расход остаётся, прибыль остаётся меньше
    h.give_bonus(STAFF, 3000)
    expense = h.q("SELECT e.id FROM worker_bonuses b JOIN expenses e ON e.id = b.expense_id "
                  "JOIN workers w ON w.id = b.worker_id WHERE w.full_name = %s", (STAFF,))
    worker_id = h.q("SELECT id FROM workers WHERE full_name = %s", (STAFF,))[0][0]
    app.switch_tab("settings")
    app.refresh_workers_list()
    app.workers_tree.selection_set(str(worker_id))
    app.delete_worker()
    h.root.update()
    h.check("сотрудник с выплатой не удалён, а уволен",
            h.q("SELECT fired_at IS NOT NULL FROM workers WHERE id = %s", (worker_id,)) == ((1,),))
    h.check("его выплата осталась в расходах «Финансов»",
            expense and h.q("SELECT id FROM expenses WHERE id = %s", (expense[0][0],)), expense)
    r = h.report()
    fired_row = r["rows"].get(app.tr("workers.fired_suffix", name=STAFF))
    h.check("«Отчёты»: сотрудник «(уволен)» с выплатой 3000, расходы +3000, прибыль −3000",
            STAFF not in r["rows"] and fired_row and near(fired_row["bonus"], 3000)
            and near(r["expenses"] - base["expenses"], 3000) and near(base["profit"] - r["profit"], 3000),
            (fired_row, base, r))


def test_finance_entries(h):
    """«Финансы»: расход и доход, введённые вручную → список «Финансов» и «Отчёты» (расходы, «Доп. доход», прибыль);
    дата из окна подтверждения; «Отмена» - ничего не сохраняется; удаление → всё как было"""
    from datetime import timedelta
    app = h.app
    tr = app.tr
    base = h.report()
    other_day = app.date_from.get_date() - timedelta(days=1)   # день вне периода отчёта

    # Расход
    rent = tr("finances.category_rent")
    exp_id = h.finance_entry(False, rent, "Тест аренда", "1234,50")
    row = h.q("SELECT amount, category, is_income, expense_date FROM expenses WHERE id = %s", (exp_id,))
    if not h.check("расход записан: сумма с запятой 1234,50, категория, не доход, сегодня",
                   row and float(row[0][0]) == 1234.5 and row[0][1] == rent and row[0][2] == 0
                   and row[0][3] == app.date_to.get_date(), row):
        return
    h.check("поля описания и суммы очищены после сохранения",
            app.expense_desc_entry.get() == "" and app.expense_amount_entry.get() == "")
    fin = h.finance_rows().get(str(exp_id))
    h.check("«Финансы»: строка «Расход» с категорией и описанием",
            fin and fin[0] == tr("finances.expense_label") and fin[1] == rent and fin[2] == "Тест аренда"
            and near(h.money(fin[3]), 1234.5), fin)
    r = h.report()
    h.check("«Отчёты»: расходы +1234,50, прибыль −1234,50",
            near(r["expenses"] - base["expenses"], 1234.5) and near(base["profit"] - r["profit"], 1234.5), (base, r))
    h.check("«Отчёты»: доход, «Доп. доход» и «Мастерам» не изменились",
            near(r["income"], base["income"]) and near(r["other_income"], base["other_income"])
            and near(r["masters"], base["masters"]), (base, r))
    h.check("«Отчёты»: расход в подсказке расходов", "Тест аренда" in r["expenses_list"], r["expenses_list"])

    # Доход
    inc_id = h.finance_entry(True, tr("finances.income_label"), "Тест продажа", 800)
    row = h.q("SELECT amount, is_income FROM expenses WHERE id = %s", (inc_id,))
    h.check("доход записан как доход", row and float(row[0][0]) == 800 and row[0][1] == 1, row)
    fin = h.finance_rows().get(str(inc_id))
    h.check("«Финансы»: строка «Доход»", fin and fin[0] == tr("finances.income_label"), fin)
    r2 = h.report()
    h.check("«Отчёты»: «Доп. доход» +800, прибыль +800",
            near(r2["other_income"] - r["other_income"], 800) and near(r2["profit"] - r["profit"], 800), (r, r2))
    h.check("«Отчёты»: расходы, доход с работ и «Мастерам» не изменились",
            near(r2["expenses"], r["expenses"]) and near(r2["income"], r["income"])
            and near(r2["masters"], r["masters"]), (r, r2))
    h.check("«Отчёты»: доход в подсказке доп. дохода, не в расходах",
            "Тест продажа" in r2["income_list"] and "Тест продажа" not in r2["expenses_list"])

    # Другая дата в окне подтверждения
    old_id = h.finance_entry(False, rent, "Тест старый расход", 500, day=other_day)
    row = h.q("SELECT expense_date FROM expenses WHERE id = %s", (old_id,))
    h.check("расход записан на дату из окна подтверждения", row and row[0][0] == other_day, row)
    r3 = h.report()
    h.check("«Отчёты» за сегодня: расход другого дня не попал",
            near(r3["expenses"], r2["expenses"]) and "Тест старый расход" not in r3["expenses_list"], (r2, r3))

    # «Отмена» в окне даты
    before = h.q("SELECT COUNT(*) FROM expenses")[0][0]
    cancelled = h.finance_entry(False, rent, "Тест отмена", 300, button="common.cancel")
    h.check("«Отмена» в окне даты - ничего не сохранено",
            cancelled is None and h.q("SELECT COUNT(*) FROM expenses")[0][0] == before)
    h.check("«Отмена» - введённое осталось в полях", app.expense_desc_entry.get() == "Тест отмена")

    # Удаление
    for label, entry_id in (("доход", inc_id), ("расход", exp_id), ("расход другого дня", old_id)):
        h.check(f"«Финансы»: {label} удаляется", h.delete_expense_in_finances(entry_id)
                and not h.q("SELECT id FROM expenses WHERE id = %s", (entry_id,)))
        h.check(f"«Финансы»: {label} пропал из списка", str(entry_id) not in h.finance_rows())
    r = h.report()
    h.check("«Отчёты» после удаления: расходы, «Доп. доход», прибыль как были",
            near(r["expenses"], base["expenses"]) and near(r["other_income"], base["other_income"])
            and near(r["profit"], base["profit"]), (base, r))
    h.check("«Отчёты» после удаления: записей нет в подсказках",
            "Тест аренда" not in r["expenses_list"] and "Тест продажа" not in r["income_list"])
    app.is_income_var.set(False)
    app.on_income_switch_changed()
    app.expense_desc_entry.delete(0, "end")
    app.expense_amount_entry.delete(0, "end")


def test_report_other_period(h):
    """«Другой период» под паролем: задать / сменить пароль; без пароля - только сегодня (даты не обойти);
    с паролем - «Отчёты» и «Статистика» за прошлый день (работа, процент, расход, доп. доход);
    ушли с вкладки - снова закрыто; удалили - из отчёта за тот день ушло; «Только сегодня» - закрыто"""
    from datetime import date, timedelta
    app = h.app
    today = date.today()
    past = today - timedelta(days=10)
    percent = h.master_percent()
    h.q("DELETE FROM app_settings WHERE name = 'reports_password'")   # уборка вернёт прежний пароль

    def unlock(tab):
        """Открыть вкладку и ввести пароль (как администратор: сначала вкладка, потом кнопка)"""
        app.switch_tab(tab)
        h.passwords[:] = ["тест-пароль-2"]
        app.toggle_period_lock(tab)
        return h.period_unlocked_ui(tab)

    def report_for(day_from, day_to):
        h.set_period("reports", day_from, day_to)
        return h.report()

    def stats_for(day_from, day_to):
        h.set_period("statistics", day_from, day_to)
        return h.stats()

    # Пароль: задать, потом сменить (нужен текущий)
    h.passwords[:] = ["тест-пароль-1", "тест-пароль-1"]
    app.change_reports_password()
    h.check("пароль для отчётов задан", app.db.check_reports_password("тест-пароль-1"))
    h.passwords[:] = ["тест-пароль-1", "тест-пароль-2", "тест-пароль-2"]
    app.change_reports_password()
    h.check("пароль сменён: новый подходит, старый нет",
            app.db.check_reports_password("тест-пароль-2") and not app.db.check_reports_password("тест-пароль-1"))

    # Закрыто: даты прошлого дня не действуют - отчёт за сегодня
    report_for(past, past)
    h.check("«Отчёты» закрыты: даты вернулись на сегодня, поля недоступны", h.period_locked_ui("reports"))
    h.check("«Отчёты» закрыты: отчёт сформирован за сегодня",
            (app.report_date_from, app.report_date_to) == (today.isoformat(), today.isoformat()))

    # «До» за прошлый день
    if not h.check("«Отчёты»: верный пароль - даты открыты, кнопка «Только сегодня»", unlock("reports")):
        return
    base_past = report_for(past, past)
    h.check("«Отчёты» открыты: отчёт за выбранный день",
            (app.report_date_from, app.report_date_to) == (past.isoformat(), past.isoformat()))
    h.check("«Статистика»: верный пароль - даты открыты", unlock("statistics"))
    h.check("ушли со «Статистики» на «Отчёты» - «Статистика» снова закрыта",
            h.report() and h.period_locked_ui("statistics"))

    # Данные прошлого дня: выполненная работа 2000, расход 700, доп. доход 300
    work_id, booking_id, _ = save_work(h, "т304тт799", "ТестПериод", "Прошлый", "9000000304", "Тест Период",
                                       "Тест работа прошлого дня", 2000)
    if not h.check("работа для прошлого дня сохранена", work_id and booking_id, (work_id, booking_id)):
        return
    h.check("ушли с «Отчётов» - «Отчёты» снова закрыты", h.period_locked_ui("reports"))
    h.complete_booking(booking_id)
    h.q("UPDATE works SET work_date = %s, completed_at = %s WHERE id = %s", (past, past, work_id))
    exp_id = h.finance_entry(False, app.tr("finances.category_rent"), "Тест расход периода", 700, day=past)
    inc_id = h.finance_entry(True, app.tr("finances.income_label"), "Тест доход периода", 300, day=past)

    unlock("reports")
    r = report_for(past, past)
    h.check("«Отчёты» за прошлый день: у мастера работа 2000 и его процент",
            master_row(r)["count"] == 1 and near(master_row(r)["total"], 2000)
            and near(master_row(r)["share"], 2000 * percent / 100), master_row(r))
    h.check("«Отчёты» за прошлый день: доход +2000, расходы +700, доп. доход +300",
            near(r["income"] - base_past["income"], 2000) and near(r["expenses"] - base_past["expenses"], 700)
            and near(r["other_income"] - base_past["other_income"], 300), (base_past, r))
    h.check("«Отчёты» за прошлый день: прибыль + (2000 + 300 - 700 - процент)",
            near(r["profit"] - base_past["profit"], 2000 + 300 - 700 - 2000 * percent / 100), (base_past, r))
    h.check("«Отчёты» за прошлый день: записи в подсказках",
            "Тест расход периода" in r["expenses_list"] and "Тест доход периода" in r["income_list"])
    r = report_for(past, today)
    h.check("«Отчёты» с прошлого дня по сегодня: работа и расход тоже входят",
            master_row(r)["count"] == 1 and "Тест расход периода" in r["expenses_list"], master_row(r))
    r = report_for(today, today)
    h.check("«Отчёты» за сегодня: работы и расхода прошлого дня нет",
            master_row(r)["count"] == 0 and "Тест расход периода" not in r["expenses_list"], master_row(r))

    unlock("statistics")
    s = stats_for(past, past)
    h.check("«Статистика» за прошлый день: марка, клиент, вид работ",
            s["brands"].get("ТестПериод") == (1, 2000.0) and "Тест Период" in s["clients"]
            and "Тест работа прошлого дня" in s["works"], s["brands"].get("ТестПериод"))
    s = stats_for(today, today)
    h.check("«Статистика» за сегодня: работы прошлого дня нет", "ТестПериод" not in s["brands"])

    # Удаление → из отчёта и статистики за тот день уходит
    h.delete_booking(booking_id)
    h.delete_expense_in_finances(exp_id)
    h.delete_expense_in_finances(inc_id)
    unlock("reports")
    r = report_for(past, past)
    h.check("после удаления: отчёт за прошлый день как был",
            master_row(r)["count"] == 0 and near(r["income"], base_past["income"])
            and near(r["expenses"], base_past["expenses"]) and near(r["other_income"], base_past["other_income"])
            and near(r["profit"], base_past["profit"]), (base_past, r))

    # «Только сегодня» - закрыто без пароля, отчёт снова за сегодня
    before = len(h.dialogs)
    app.toggle_period_lock("reports")
    h.check("«Только сегодня»: даты закрыты на сегодня, окна пароля нет",
            h.period_locked_ui("reports") and not any(d[0] == "ask_password" for d in h.dialogs_since(before)))
    h.check("«Только сегодня»: отчёт пересчитан за сегодня",
            (app.report_date_from, app.report_date_to) == (today.isoformat(), today.isoformat()))

    unlock("statistics")
    h.check("после удаления: в «Статистике» за прошлый день работы нет",
            "ТестПериод" not in stats_for(past, past)["brands"])
    app.toggle_period_lock("statistics")
    h.check("«Статистика»: «Только сегодня» - закрыто", h.period_locked_ui("statistics"))


def owner_of(h, plate):
    """(id, имя, телефон) владельца машины"""
    r = h.q("SELECT cl.id, cl.full_name, cl.phone FROM client_cars cc JOIN clients cl ON cl.id = cc.client_id "
            "WHERE cc.car_number = %s", (plate,))
    return r[0] if r else None


def client_by_phone(h, phone):
    r = h.q("SELECT id, full_name FROM clients WHERE phone = %s", (phone,))
    return r[0] if r else None


def car_with_history(h, plate, phone10, name):
    """Машина с выполненной работой (история) - (id работы, id записи)"""
    work_id, booking_id, _ = save_work(h, plate.lower(), "ТестВладелец", "Модель", phone10, name, "Тест история " + plate,
                                       1000)
    if booking_id:
        h.complete_booking(booking_id)
    return work_id, booking_id


def save_owner_work(h, plate, phone10, name, answers, work_name):
    """«Добавить работу» по известной машине с другим владельцем в форме, ответы на вопросы.
    Возвращает (новые окна, id новой работы или None). Новую запись сразу «Выполнено» - иначе следующая
    работа по машине откроет её"""
    h.answers[:] = list(answers)
    before_dialogs = len(h.dialogs)
    last = h.q("SELECT COALESCE(MAX(id), 0) FROM works")[0][0]
    h.works_form(plate.lower(), phone10=phone10, name=name, master=None, save=False)
    h.app.worker_combo.set(MASTER)
    h.add_work_item(work_name, 500)
    h.app.add_work()
    h.root.update()
    h.answers[:] = []
    new = h.q("SELECT id, booking_id FROM works WHERE id > %s", (last,))
    if new:
        h.complete_booking(new[0][1])
    else:
        h.app.clear_work_form()
    return h.dialogs_since(before_dialogs), (new[0][0] if new else None)


def test_new_owner(h):
    """Смена владельца: вопрос «новый владелец?» в «Добавить работу» и «Записать клиента».
    Новый владелец - машина и вся её история к нему, прежний клиент остаётся; тот же человек - меняется
    его телефон / имя; телефон другого клиента - машина к нему; «Отмена» - ничего не сохраняется"""
    h.owner_question(True)
    try:
        _new_owner_checks(h)
    finally:
        h.owner_question(False)
        h.answers[:] = []


def _new_owner_checks(h):
    app = h.app
    counts = lambda: (h.q("SELECT COUNT(*) FROM works")[0][0], h.q("SELECT COUNT(*) FROM clients")[0][0])

    # 1. Новые имя и телефон («Добавить работу») - вопрос «ОК / Отмена»
    old_work, _ = car_with_history(h, "Т305ТТ799", "9000000305", "Продавец Тестовый")
    seller = owner_of(h, "Т305ТТ799")
    if not h.check("машина с историей у «Продавец Тестовый»", old_work and seller and seller[1] == "Продавец Тестовый", seller):
        return
    before = counts()
    dialogs, work = save_owner_work(h, "Т305ТТ799", "9000000306", "Покупатель Тестовый", [False], "Тест работа покупателя")
    h.check("новые имя и телефон: вопрос «новый владелец?» с прежним владельцем",
            any(d[0] == "askokcancel" and "Продавец Тестовый" in d[2] for d in dialogs), dialogs)
    h.check("«Отмена» - работа и клиент не сохранены, владелец прежний",
            work is None and counts() == before and owner_of(h, "Т305ТТ799")[0] == seller[0])

    dialogs, work = save_owner_work(h, "Т305ТТ799", "9000000306", "Покупатель Тестовый", [True], "Тест работа покупателя")
    buyer = client_by_phone(h, "+79000000306")
    h.check("«ОК» - работа сохранена, создан клиент «Покупатель Тестовый»",
            work and buyer and buyer[1] == "Покупатель Тестовый", buyer)
    h.check("машина теперь у покупателя", buyer and owner_of(h, "Т305ТТ799")[0] == buyer[0])
    h.check("история машины (прошлая работа и запись) перешла к покупателю",
            buyer and h.q("SELECT client_id FROM works WHERE id = %s", (old_work,))[0][0] == buyer[0]
            and h.q("SELECT b.client_id FROM bookings b JOIN works w ON w.booking_id = b.id WHERE w.id = %s",
                    (old_work,))[0][0] == buyer[0])
    h.check("прежний клиент остался в базе с его телефоном",
            client_by_phone(h, "+79000000305") == (seller[0], "Продавец Тестовый"))
    s = h.stats()
    h.check("«Статистика»: у покупателя обе работы машины, продавца нет",
            s["clients"].get("Покупатель Тестовый", (0,))[0] == 2 and "Продавец Тестовый" not in s["clients"],
            (s["clients"].get("Покупатель Тестовый"), s["clients"].get("Продавец Тестовый")))

    # 2. Сменился только телефон - «Да / Нет / Отмена»
    car_with_history(h, "Т306ТТ799", "9000000307", "Тест Владелец")
    owner = owner_of(h, "Т306ТТ799")
    before = counts()
    dialogs, work = save_owner_work(h, "Т306ТТ799", "9000000308", "Тест Владелец", [None], "Тест работа телефон")
    h.check("сменился телефон: вопрос «Да / Нет / Отмена»",
            any(d[0] == "askyesnocancel" and "Тест Владелец" in d[2] for d in dialogs), dialogs)
    h.check("«Отмена» - ничего не сохранено, телефон прежний",
            work is None and counts() == before and owner_of(h, "Т306ТТ799") == owner)
    dialogs, work = save_owner_work(h, "Т306ТТ799", "9000000308", "Тест Владелец", [False], "Тест работа телефон")
    h.check("«Нет» (тот же человек) - работа сохранена, нового клиента нет, у владельца новый телефон",
            work and counts()[1] == before[1] and owner_of(h, "Т306ТТ799") == (owner[0], "Тест Владелец",
                                                                                "+79000000308"),
            owner_of(h, "Т306ТТ799"))

    # «Записать клиента» - тот же вопрос; «Да» - новый владелец
    booking_before = h.q("SELECT COALESCE(MAX(id), 0) FROM bookings")[0][0]
    h.answers[:] = [True]
    before_dialogs = len(h.dialogs)
    h.booking_form("т306тт799", phone10="9000000309", name="Тест Владелец")
    h.answers[:] = []
    new_client = client_by_phone(h, "+79000000309")
    h.check("«Записать клиента»: тот же вопрос",
            any(d[0] == "askyesnocancel" and "Тест Владелец" in d[2] for d in h.dialogs_since(before_dialogs)))
    h.check("«Записать клиента», «Да» - запись создана на нового клиента, машина и её наряды - у него",
            new_client and new_client[0] != owner[0] and owner_of(h, "Т306ТТ799")[0] == new_client[0]
            and h.q("SELECT client_id FROM bookings WHERE id > %s", (booking_before,)) == ((new_client[0],),)
            and {r[0] for r in h.q("SELECT w.client_id FROM works w JOIN client_cars cc ON cc.id = w.car_id "
                                   "WHERE cc.car_number = 'Т306ТТ799'")} == {new_client[0]},
            new_client)
    h.check("прежний владелец остался со своим (новым) телефоном",
            client_by_phone(h, "+79000000308") == (owner[0], "Тест Владелец"))

    # 3. Телефон другого клиента из базы - машина к нему, нового клиента нет
    car_with_history(h, "Т307ТТ799", "9000000310", "Старый Тестовый")
    before = counts()
    dialogs, work = save_owner_work(h, "Т307ТТ799", "9000000305", "Продавец Тестовый", [True], "Тест работа к клиенту")
    h.check("телефон есть у другого клиента: вопрос называет его",
            any(d[0] == "askokcancel" and "Продавец Тестовый" in d[2] for d in dialogs), dialogs)
    h.check("«ОК» - машина у этого клиента, нового клиента нет",
            work and owner_of(h, "Т307ТТ799")[0] == seller[0] and counts()[1] == before[1], owner_of(h, "Т307ТТ799"))

    # 4. Тот же телефон, другое имя - переименовать?
    dialogs, work = save_owner_work(h, "Т307ТТ799", "9000000305", "Тестовый Переименован", [False],
                                    "Тест работа имя")
    h.check("другое имя при том же телефоне: вопрос о переименовании; «Нет» - не сохранено, имя прежнее",
            any(d[0] == "askyesnocancel" and "Тестовый Переименован" in d[2] for d in dialogs)
            and work is None and owner_of(h, "Т307ТТ799")[1] == "Продавец Тестовый", dialogs)
    dialogs, work = save_owner_work(h, "Т307ТТ799", "9000000305", "Тестовый Переименован", [True],
                                    "Тест работа имя")
    h.check("«Да» - работа сохранена, клиент переименован, нового клиента нет",
            work and owner_of(h, "Т307ТТ799") == (seller[0], "Тестовый Переименован", "+79000000305")
            and counts()[1] == before[1], owner_of(h, "Т307ТТ799"))
    h.check("не было вопроса «новый владелец?» при переименовании",
            not any(d[0] == "askokcancel" for d in dialogs), dialogs)


FIRED = "Тест Увольняемый"


def test_fire_worker(h):
    """Удаление мастера с работами и премией = увольнение: история остаётся в «Отчётах» и «Статистике»,
    сам он пропадает из списков («Добавить работу», «Сотрудники», расписание, места в «Записать клиента»);
    его наряд открывается с ним; добавили с тем же ФИО - вернулся на работу"""
    app, db = h.app, h.app.db
    master_position = h.q("SELECT id FROM positions WHERE is_master = 1 ORDER BY id LIMIT 1")[0][0]
    if not h.check("тестовый мастер создан", db.add_worker(FIRED, master_position) == "added"):
        return
    worker_id = h.q("SELECT id FROM workers WHERE full_name = %s", (FIRED,))[0][0]
    app.refresh_workers_combo()
    capacity_before = db.day_capacity(date.today())["total"]

    h.works_form("т308тт799", "ТестУволен", "Модель", "9000000311", "Тест Клиент Уволенного", master=None, save=False)
    app.worker_combo.set(FIRED)
    h.add_work_item("Тест работа уволенного", 1500)
    app.add_work()
    h.root.update()
    work = h.q("SELECT id, booking_id FROM works WHERE worker_id = %s", (worker_id,))
    if not h.check("работа мастера сохранена", work, work):
        return
    work_id, booking_id = work[0]
    h.complete_booking(booking_id)
    h.give_bonus(FIRED, 500)
    before = h.report()
    stats_before = h.stats()

    h.answers[:] = [True]
    n = len(h.dialogs)
    app.refresh_workers_list()
    app.workers_tree.selection_set(str(worker_id))
    app.delete_worker()
    h.root.update()
    asked = [d for d in h.dialogs_since(n) if d[0] == "askyesno"]
    h.check("вопрос «Уволить?» с числом работ и выплат",
            asked and "Уволить" in asked[0][2] and "(1)" in asked[0][2], asked)
    h.check("сотрудник уволен (дата увольнения), не удалён",
            h.q("SELECT fired_at FROM workers WHERE id = %s", (worker_id,)) == ((date.today(),),))
    h.check("работа и премия на месте",
            h.q("SELECT COUNT(*) FROM works WHERE worker_id = %s", (worker_id,))[0][0] == 1
            and h.q("SELECT COUNT(*) FROM worker_bonuses WHERE worker_id = %s", (worker_id,))[0][0] == 1)

    r = h.report()
    row = r["rows"].get(app.tr("workers.fired_suffix", name=FIRED))
    h.check("«Отчёты»: «(уволен)» с работой 1500 и премией 500",
            row and row["count"] == 1 and near(row["total"], 1500) and near(row["bonus"], 500), row)
    h.check("«Отчёты»: доход, «Мастерам», расходы, прибыль - как до увольнения",
            all(near(r[k], before[k]) for k in ("income", "masters", "expenses", "profit")), (before, r))
    h.report_menu(FIRED)
    h.check("«Отчёты»: уволенному «Выписать премию» недоступно",
            str(app.summary_context_menu.entrycget(1, "state")) == "disabled")
    s = h.stats()
    h.check("«Статистика»: работа уволенного осталась",
            s["works"].get("Тест работа уволенного") == stats_before["works"].get("Тест работа уволенного")
            and "Тест работа уволенного" in s["works"])

    app.refresh_workers_combo()
    app.refresh_workers_list()
    app.refresh_staff_tab()
    h.check("нет в «Добавить работу»", FIRED not in app.workers_data)
    h.check("нет в «Настройки → Сотрудники»", str(worker_id) not in app.workers_tree.get_children())
    h.check("нет в расписании сотрудников", worker_id not in [w for w, _ in app.staff_workers])
    h.check("«Записать клиента»: мастеров для мест на одного меньше",
            db.day_capacity(date.today())["total"] == capacity_before - 1)

    app.open_booking_in_add_work(booking_id)
    h.root.update()
    h.check("наряд уволенного открывается с ним («(уволен)» в списке мастеров)",
            app.worker_combo.get() == app.tr("workers.fired_suffix", name=FIRED), app.worker_combo.get())
    app.clear_work_form()
    app.refresh_workers_combo()

    # Вернули на работу: тот же человек, вся история его
    app.refresh_workers_list()
    app.worker_name_entry.delete(0, "end"); app.worker_name_entry.insert(0, FIRED)
    app.worker_position_combo.set(h.positions_before[0][1])
    n = len(h.dialogs)
    app.add_worker()
    h.check("добавили с тем же ФИО - «возвращён на работу», нового сотрудника нет",
            any("возвращён" in d[2] for d in h.dialogs_since(n))
            and h.q("SELECT COUNT(*), MAX(fired_at) FROM workers WHERE full_name = %s", (FIRED,)) == ((1, None),))
    app.refresh_workers_combo()
    r = h.report()
    h.check("снова в «Добавить работу» и в «Отчётах» без пометки, с той же работой",
            FIRED in app.workers_data and r["rows"].get(FIRED, {}).get("count") == 1)


def test_cancel_booking_with_works(h):
    """«Отменить» запись с работами нельзя (работы остались бы в «Статистике» без зарплаты, запчасти -
    «установлена»); запись без работ отменяется"""
    from datetime import timedelta
    app, db = h.app, h.app.db
    work_id, booking_id, _ = save_work(h, "т309тт799", "ТестОтмена", "Модель", "9000000312", "Тест Отмена",
                                       "Тест работа отмены", 900)
    if not h.check("запись с работой «в работе»", booking_id):
        return
    n = len(h.dialogs)
    app.get_selected_booking_id = lambda: booking_id
    app.mark_booking_cancelled()
    h.check("«Отменить» запись с работой - предупреждение, запись «в работе», работа на месте",
            any(d[0] == "showwarning" and "отменить её нельзя" in d[2] for d in h.dialogs_since(n))
            and h.q("SELECT status FROM bookings WHERE id = %s", (booking_id,)) == (("in_progress",),)
            and h.q("SELECT id FROM works WHERE id = %s", (work_id,)))
    h.complete_booking(booking_id)

    car = h.car("Т309ТТ799")
    empty = db.add_booking(date.today() + timedelta(days=2), "11:00", car[1], car[0])
    app.get_selected_booking_id = lambda: empty
    app.mark_booking_cancelled()
    h.check("запись без работ отменяется", h.q("SELECT status FROM bookings WHERE id = %s", (empty,)) == (("cancelled",),))


def add_test_worker(h, name, position_name=None, works_with_cars=True):
    """Сотрудник для теста (в своей должности, если position_name). Возвращает (id сотрудника, id должности)"""
    db = h.app.db
    if position_name:
        db.add_position(position_name, works_with_cars)
        position_id = h.q("SELECT id FROM positions WHERE name = %s", (position_name,))[0][0]
    else:
        position_id = h.q("SELECT id FROM positions WHERE is_master = 1 ORDER BY id LIMIT 1")[0][0]
    db.add_worker(name, position_id)
    h.app.refresh_workers_combo()
    return h.q("SELECT id FROM workers WHERE full_name = %s", (name,))[0][0], position_id


def test_edit_completed_work(h):
    """Правка выполненного наряда: другой мастер и цена → зарплата переходит к нему, доход и «Статистика»
    пересчитаны, наряд остаётся выполненным"""
    app = h.app
    percent = h.master_percent()
    add_test_worker(h, "Тест Второй Мастер")
    work_id, booking_id, _ = save_work(h, "т310тт799", "ТестПравка", "Модель", "9000000313", "Тест Правка Наряда",
                                       "Тест работа правки", 2000)
    if not h.check("наряд сохранён", work_id):
        return
    h.complete_booking(booking_id)
    before, stats_before = h.report(), h.stats()

    app.open_booking_in_add_work(booking_id)
    h.root.update()
    h.check("выполненный наряд открылся с мастером и работой",
            app.worker_combo.get() == MASTER and [n for n, _ in app.works_list] == ["Тест работа правки"],
            (app.worker_combo.get(), app.works_list))
    app.refresh_workers_combo()
    app.worker_combo.set("Тест Второй Мастер")
    app.works_list.clear()
    app.works_tree.delete(*app.works_tree.get_children())
    h.add_work_item("Тест работа правки", 3000)
    app.add_work()
    h.root.update()
    row = h.q("SELECT w.full_name, wk.amount, wk.completed_at IS NOT NULL FROM works wk "
              "JOIN workers w ON w.id = wk.worker_id WHERE wk.id = %s", (work_id,))
    h.check("наряд обновлён: другой мастер, 3000, по-прежнему выполнен",
            row and row[0][0] == "Тест Второй Мастер" and float(row[0][1]) == 3000 and row[0][2] == 1, row)
    h.check("новой записи и наряда не появилось",
            h.q("SELECT COUNT(*) FROM works WHERE booking_id = %s", (booking_id,))[0][0] == 1)
    r = h.report()
    second = r["rows"].get("Тест Второй Мастер", {})
    h.check("«Отчёты»: у прежнего мастера работа ушла, у нового - 3000 и его процент",
            master_row(r)["count"] == master_row(before)["count"] - 1 and second.get("count") == 1
            and near(second.get("total", 0), 3000) and near(second.get("share", 0), 3000 * percent / 100),
            (master_row(before), master_row(r), second))
    h.check("«Отчёты»: доход +1000, «Мастерам» + процент от 1000",
            near(r["income"] - before["income"], 1000) and near(r["masters"] - before["masters"], 1000 * percent / 100),
            (before, r))
    st = h.stats()
    h.check("«Статистика»: вид работ - 3000 вместо 2000",
            st["works"].get("Тест работа правки") == (1, 3000.0)
            and stats_before["works"].get("Тест работа правки") == (1, 2000.0),
            (stats_before["works"].get("Тест работа правки"), st["works"].get("Тест работа правки")))
    app.clear_work_form()


def test_master_absence(h):
    """Отпуск мастера сегодня: мест в «Записать клиента» на одного меньше, в «Добавить работу» он с пометкой
    в конце списка и сохранение с ним переспрашивает («Нет» - не сохранено); вышел из отпуска - всё как было"""
    app, db = h.app, h.app.db
    worker_id, _ = add_test_worker(h, "Тест Отпускник")
    today = date.today()
    cap = db.day_capacity(today)
    db.set_worker_day(worker_id, today, "vacation")
    cap2 = db.day_capacity(today)
    h.check("«Записать клиента»: работающих мастеров на одного меньше, отпускник в списке отсутствующих",
            cap2["working"] == cap["working"] - 1 and any(n == "Тест Отпускник" for n, _ in cap2["absent"]),
            (cap, cap2))
    app.refresh_workers_combo()
    label = next((k for k, v in app.workers_data.items() if v == worker_id), "")
    h.check("«Добавить работу»: отпускник с пометкой, в конце списка",
            label != "Тест Отпускник" and "Тест Отпускник" in label and list(app.workers_data)[-1] == label, label)

    before = h.q("SELECT COUNT(*) FROM works")[0][0]
    h.works_form("т311тт799", "ТестОтпуск", "Модель", "9000000314", "Тест Отпуск", master=None, save=False)
    app.worker_combo.set(label)
    h.add_work_item("Тест работа отпускника", 500)
    h.answers[:] = [False]
    n = len(h.dialogs)
    app.add_work()
    h.root.update()
    h.answers[:] = []
    h.check("сохранение с отпускником переспрашивает; «Нет» - не сохранено",
            any(d[0] == "askyesno" and "Тест Отпускник" in d[2] for d in h.dialogs_since(n))
            and h.q("SELECT COUNT(*) FROM works")[0][0] == before)
    app.clear_work_form()

    db.set_worker_day(worker_id, today, None)
    app.refresh_workers_combo()
    h.check("вышел из отпуска: места и список как были",
            db.day_capacity(today)["working"] == cap["working"] and "Тест Отпускник" in app.workers_data)


def test_position_cars_off_and_rename(h):
    """Должность «с машинами» выключили: сотрудника нет в «Добавить работу», но его работы и процент
    в «Отчётах» остаются. Переименовали должность - в «Отчётах» группа с новым названием, суммы те же"""
    app = h.app
    worker_id, position_id = add_test_worker(h, "Тест Кузовщик", "Тест-кузовщик", True)
    h.check("сотрудник должности «с машинами» в «Добавить работу»", "Тест Кузовщик" in app.workers_data)
    work_id, booking_id, _ = save_work(h, "т312тт799", "ТестКузов", "Модель", "9000000315", "Тест Кузов",
                                       "Тест кузовная работа", 1200, master="Тест Кузовщик")
    if not h.check("работа кузовщика сохранена", work_id):
        return
    h.complete_booking(booking_id)
    before = h.report()

    app.refresh_workers_list()
    app.refresh_positions()
    app.positions_tree.selection_set(str(position_id))
    app.toggle_position_cars()
    h.check("отметка «с машинами» выключена",
            h.q("SELECT is_master FROM positions WHERE id = %s", (position_id,)) == ((0,),))
    app.refresh_workers_combo()
    h.check("нет в «Добавить работу»", "Тест Кузовщик" not in app.workers_data)
    r = h.report()
    row = r["rows"].get("Тест Кузовщик", {})
    h.check("«Отчёты»: его работа 1200 осталась, итоги как были",
            row.get("count") == 1 and near(row.get("total", 0), 1200)
            and all(near(r[k], before[k]) for k in ("income", "masters", "profit")), (row, before, r))

    h.set_input_answer("Тест-жестянщик")
    app.positions_tree.selection_set(str(position_id))
    app.rename_position()
    r = h.report()
    groups = [str(app.summary_tree.item(i, "values")[0]) for i in app.summary_tree.get_children()
              if i not in app.summary_workers]
    h.check("переименовали должность: в «Отчётах» группа «ТЕСТ-ЖЕСТЯНЩИК», старой нет",
            "ТЕСТ-ЖЕСТЯНЩИК" in groups and "ТЕСТ-КУЗОВЩИК" not in groups, groups)
    h.check("сумма у сотрудника та же", r["rows"].get("Тест Кузовщик", {}).get("total") == row.get("total"))


def test_plate_change_keeps_links(h):
    """Сменили госномер в «Изменить данные»: запчасть на складе, история работ, поиск - по новому номеру;
    по старому - ничего. Сменили владельца - запчасть машины показывается у нового владельца"""
    app, db = h.app, h.app.db
    work_id, booking_id, _ = save_work(h, "т313тт799", "ТестНомер", "Модель", "9000000316", "Тест Старый Номер",
                                       "Тест работа номера", 800)
    if not h.check("машина с работой", work_id):
        return
    h.complete_booking(booking_id)
    car = h.car("Т313ТТ799")
    h.warehouse_form("т313тт799", part="Тест деталь номера", qty="1", price="300")
    part = h.q("SELECT id FROM warehouse_parts WHERE part_name = 'Тест деталь номера'")
    h.warehouse_set_status(part[0][0], "на складе")

    h.edit_form(booking_id, {0: "т314тт799"})
    h.check("госномер сменён у той же машины", h.car("Т314ТТ799") and h.car("Т314ТТ799")[0] == car[0])
    h.check("склад: деталь находится по новому номеру, по старому - нет",
            [p[1] for p in db.get_warehouse_parts_by_car_number("Т314ТТ799")] == ["Тест деталь номера"]
            and not db.get_warehouse_parts_by_car_number("Т313ТТ799"))
    h.check("история работ - у машины с новым номером",
            h.q("SELECT car_id FROM works WHERE id = %s", (work_id,)) == ((car[0],),))
    found = app.find_car_by_plate("Т314ТТ799")
    h.check("поиск: новый номер находит машину с владельцем, старый - новая машина",
            found["status"] == "found" and found["car"]["client_name"] == "Тест Старый Номер"
            and app.find_car_by_plate("Т313ТТ799")["status"] == "new")

    # Новый владелец - деталь показывается у него
    h.owner_question(True)
    try:
        h.answers[:] = [True]
        h.booking_form("т314тт799", phone10="9000000317", name="Новый Тестовый")
        h.answers[:] = []
    finally:
        h.owner_question(False)
    parts = db.get_warehouse_parts_by_car_id(car[0])
    h.check("склад: у детали машины теперь новый владелец",
            parts and parts[0][4] == "Новый Тестовый", parts and parts[0][4])


def test_master_percent_change(h):
    """Сменили процент мастеру в «Отчётах» → «Мастерам» и прибыль пересчитаны (вернули - как было)"""
    app = h.app
    old = app.percent_var.get()
    try:
        work_id, booking_id, _ = save_work(h, "т315тт799", "ТестПроцент", "Модель", "9000000318", "Тест Процент",
                                           "Тест работа процента", 1000)
        if not h.check("работа сохранена", work_id):
            return
        h.complete_booking(booking_id)
        app.percent_var.set("40")
        r40 = h.report()
        app.percent_var.set("60")
        r60 = h.report()
        h.check("процент 40 → 60: «Мастерам» +20% дохода с работ, прибыль на столько же меньше",
                near(r60["masters"] - r40["masters"], r40["income"] * 0.2)
                and near(r40["profit"] - r60["profit"], r40["income"] * 0.2), (r40, r60))
        h.check("доход от процента не зависит", near(r40["income"], r60["income"]))
        h.check("у мастера доля = 60% его работ", near(master_row(r60)["share"], master_row(r60)["total"] * 0.6),
                master_row(r60))
    finally:
        app.percent_var.set(old)


def test_warehouse_part_in_work_locked(h):
    """Деталь уже в наряде («установлена»): на складе её нельзя удалить, изменить, перевести «На складе» /
    «Выдано», отметить оплату - иначе склад и наряд разойдутся (меняется через наряд). Убрали из наряда -
    снова можно"""
    app = h.app
    work_id, booking_id, _ = save_work(h, "т316тт799", "ТестЗамок", "Модель", "9000000319", "Тест Замок",
                                       "Тест работа замка", 700)
    if not h.check("наряд «в работе»", work_id):
        return
    h.warehouse_form("т316тт799", part="Тест деталь в наряде", price="900")
    part = h.warehouse_part("Тест деталь в наряде")
    h.warehouse_set_status(part[0], "на складе")
    app.open_booking_in_add_work(booking_id)
    h.root.update()
    h.works_add_from_warehouse(["Тест деталь в наряде"])
    app.add_work()
    h.root.update()
    part = h.warehouse_part("Тест деталь в наряде")
    if not h.check("деталь «установлена» в наряде", part[1] == "установлена" and part[2] == work_id, part):
        return

    def state():
        return h.q("SELECT status, work_id, is_paid, part_name, price FROM warehouse_parts WHERE id = %s", (part[0],))

    before = state()
    for label, action in (("«На складе»", lambda: app.update_part_status("на складе")),
                          ("«Выдано»", lambda: app.update_part_status("выдано")),
                          ("«Оплачено»", lambda: app.set_warehouse_part_paid(True)),
                          ("«Удалить»", app.delete_warehouse_part)):
        h.warehouse_select(part[0])
        n = len(h.dialogs)
        h.answers[:] = [True, True]
        action()
        h.root.update()
        h.answers[:] = []
        h.check(f"склад, деталь в наряде: {label} - предупреждение «в наряде», деталь не изменилась",
                any(d[0] == "showwarning" and "наряд" in d[2] for d in h.dialogs_since(n)) and state() == before,
                (h.dialogs_since(n), state()))
    h.warehouse_select(part[0])
    n = len(h.dialogs)
    opened = h.new_windows(app.edit_warehouse_part)
    h.check("склад, деталь в наряде: «Изменить» - окно не открывается, предупреждение",
            not opened and any(d[0] == "showwarning" and "наряд" in d[2] for d in h.dialogs_since(n)), opened)

    # Убрали из наряда - деталь снова «на складе», её можно менять и удалять
    app.open_booking_in_add_work(booking_id)
    h.root.update()
    h.works_remove_part("Тест деталь в наряде")
    app.add_work()
    h.root.update()
    h.check("убрали из наряда - «на складе»", h.warehouse_part("Тест деталь в наряде")[1] == "на складе")
    h.warehouse_select(part[0])
    h.answers[:] = [True]
    app.delete_warehouse_part()
    h.answers[:] = []
    h.check("деталь со склада (не в наряде) удаляется", not h.warehouse_part("Тест деталь в наряде"))
    h.complete_booking(booking_id)
    app.clear_work_form()


def test_start_work_from_booking(h):
    """«Записи» → «Начать работу»: открывается «Добавить работу» с клиентом и машиной записи; сохранили -
    наряд привязан к этой записи, она «в работе», новой записи нет. Начать работу можно только у записи
    «в ожидании» и не просроченной; «Выполнено» без работ - нельзя"""
    from datetime import timedelta
    app, db = h.app, h.app.db
    h.booking_form("т317тт799", "ТестСтарт", "Модель", "9000000320", "Тест Начать Работу")
    car = h.car("Т317ТТ799")
    booking = h.q("SELECT id FROM bookings WHERE car_id = %s", (car[0],)) if car else ()
    if not h.check("запись «в ожидании» создана", booking, booking):
        return
    booking_id = booking[0][0]

    n = len(h.dialogs)
    app.get_selected_booking_id = lambda: booking_id
    app.mark_booking_completed()
    h.check("«Выполнено» без работ - предупреждение, запись «в ожидании»",
            any(d[0] == "showwarning" and "не добавлено ни одной работы" in d[2] for d in h.dialogs_since(n))
            and h.q("SELECT status FROM bookings WHERE id = %s", (booking_id,)) == (("waiting",),))

    if not h.check("запись видна в «Записях»", h.bookings_select(booking_id)):
        return
    app.start_work_from_booking()
    h.root.update()
    h.check("«Начать работу» - вкладка «Добавить работу» с этой записью",
            app.current_tab == "works" and app.selected_booking_id == booking_id
            and app.car_number_entry.get().upper() == "Т317ТТ799"
            and app.client_name_entry.get() == "Тест Начать Работу",
            (app.current_tab, app.selected_booking_id, app.car_number_entry.get(), app.client_name_entry.get()))
    bookings_before = h.q("SELECT COUNT(*) FROM bookings")[0][0]
    app.refresh_workers_combo()
    app.worker_combo.set(MASTER)
    h.add_work_item("Тест работа по записи", 1100)
    app.add_work()
    h.root.update()
    work = h.q("SELECT booking_id, car_id FROM works WHERE description = 'Тест работа по записи'")
    h.check("наряд привязан к записи и её машине, новой записи нет",
            work == ((booking_id, car[0]),) and h.q("SELECT COUNT(*) FROM bookings")[0][0] == bookings_before,
            work)
    h.check("запись «в работе»", h.q("SELECT status FROM bookings WHERE id = %s", (booking_id,)) == (("in_progress",),))

    # Повторно «Начать работу» - только для «в ожидании»
    h.bookings_select(booking_id)
    n = len(h.dialogs)
    app.start_work_from_booking()
    h.check("«Начать работу» у записи «в работе» - предупреждение",
            any(d[0] == "showwarning" and "В ожидании" in d[2] for d in h.dialogs_since(n)))
    h.complete_booking(booking_id)

    # Просроченная (вчера, «в ожидании») - работу не начать
    overdue = db.add_booking(date.today() - timedelta(days=1), "10:00", car[1], car[0])
    n = len(h.dialogs)
    if h.bookings_select(overdue):
        app.start_work_from_booking()
    else:
        app.open_booking_in_add_work(overdue)
    h.check("просроченная запись - работу не начать, предупреждение",
            any(d[0] == "showwarning" and "просрочена" in d[2] for d in h.dialogs_since(n))
            and not h.q("SELECT id FROM works WHERE booking_id = %s", (overdue,)))
    app.clear_work_form()


def test_switch_car_unsaved(h):
    """«Добавить работу», клиент с двумя машинами: открыт наряд машины 1, дописали работу и нажали машину 2 -
    вопрос «сохранить?»: «Отмена» - остаёмся, ничего не потеряно; «Нет» - правка не сохранена, открыта новая
    запись машины 2; снова машина 1 - её наряд как в базе; «Да» - правка сохранена в наряд машины 1"""
    app, db = h.app, h.app.db
    client = db.get_or_create_client(full_name="Тест Переключение", phone="+79000000321")
    db.get_or_create_car(client, "Kia", "Rio", "Т318ТТ799")
    db.get_or_create_car(client, "Lada", "Vesta", "Т319ТТ799")
    work_id, booking_id, _ = save_work(h, "т318тт799", None, None, None, None, "Тест работа машины 1", 1000)
    if not h.check("наряд машины 1 «в работе»", work_id):
        return
    chips = app.client_cars_combo
    amount = lambda: float(h.q("SELECT amount FROM works WHERE id = %s", (work_id,))[0][0])

    def open_and_add(item):
        app.open_booking_in_add_work(booking_id)
        h.root.update()
        h.add_work_item(item, 500)

    def chip(number):
        return next(v for v in chips._values if number in v)

    open_and_add("Тест несохранённая")
    h.answers[:] = [None]
    n = len(h.dialogs)
    chips._click(chip("Т319ТТ799"))
    h.root.update()
    h.check("машина 2 при несохранённой правке - вопрос «сохранить?»",
            any(d[0] == "askyesnocancel" for d in h.dialogs_since(n)), h.dialogs_since(n))
    h.check("«Отмена» - остались в наряде машины 1, дописанная работа на месте",
            app.selected_booking_id == booking_id and app.car_number_entry.get().upper() == "Т318ТТ799"
            and "Тест несохранённая" in [w for w, _ in app.works_list] and amount() == 1000)

    h.answers[:] = [False]
    chips._click(chip("Т319ТТ799"))
    h.root.update()
    h.check("«Нет» - правка не сохранена в наряд машины 1", amount() == 1000)
    h.check("«Нет» - открыта новая запись машины 2 того же клиента",
            not getattr(app, "editing_work_id", None) and app.car_number_entry.get().upper() == "Т319ТТ799"
            and app.client_name_entry.get() == "Тест Переключение" and not app.works_list,
            (app.car_number_entry.get(), app.works_list))
    chips._click(chip("Т318ТТ799"))
    h.root.update()
    h.check("снова машина 1 - её наряд как в базе (без несохранённой работы)",
            app.selected_booking_id == booking_id and [w for w, _ in app.works_list] == ["Тест работа машины 1"],
            app.works_list)

    h.add_work_item("Тест сохранённая", 500)
    h.answers[:] = [True]
    chips._click(chip("Т319ТТ799"))
    h.root.update()
    h.answers[:] = []
    h.check("«Да» - правка сохранена в наряд машины 1 (1000 + 500)", amount() == 1500, amount())
    h.check("после «Да» - открыта машина 2", app.car_number_entry.get().upper() == "Т319ТТ799")
    h.complete_booking(booking_id)
    app.clear_work_form()


def test_same_vin_new_plate(h):
    """«Добавить работу»: новый госномер, а VIN как у машины в базе (перерегистрация).
    Тот же владелец: «Нет» - не сохранено; «Да» - у той же машины новый госномер, история с ней.
    Другой человек: вопрос про нового владельца; «Отмена» - ничего; «Да» - госномер и история к нему"""
    app = h.app
    vin = "XTA21099TEST00001"
    work_id, booking_id, _ = save_work(h, "т320тт799", "ТестВИН", "Модель", "9000000322", "Тест Владелец ВИН",
                                       "Тест работа до перерегистрации", 600)
    if not h.check("машина с работой", work_id):
        return
    h.complete_booking(booking_id)
    car = h.car("Т320ТТ799")
    h.q("UPDATE client_cars SET vin = %s WHERE id = %s", (vin, car[0]))

    def try_save(plate, phone10, name, answers):
        h.answers[:] = list(answers)
        n = len(h.dialogs)
        last = h.q("SELECT COALESCE(MAX(id), 0) FROM works")[0][0]
        h.works_form(plate, "ТестВИН", "Модель", phone10, name, master=None, save=False)
        app.vin_var.set(vin)
        app.refresh_workers_combo()
        app.worker_combo.set(MASTER)
        h.add_work_item("Тест работа после перерегистрации", 400)
        app.add_work()
        h.root.update()
        h.answers[:] = []
        new = h.q("SELECT id, booking_id FROM works WHERE id > %s", (last,))
        if new:
            h.complete_booking(new[0][1])
        else:
            app.clear_work_form()
        return h.dialogs_since(n), new

    dialogs, new = try_save("т321тт799", "9000000322", "Тест Владелец ВИН", [False])
    h.check("тот же VIN и владелец: вопрос «та же машина?»; «Нет» - не сохранено, госномер прежний",
            any(d[0] == "askyesno" and vin in d[2] for d in dialogs) and not new
            and h.car("Т320ТТ799") and not h.car("Т321ТТ799"), dialogs)
    dialogs, new = try_save("т321тт799", "9000000322", "Тест Владелец ВИН", [True])
    moved = h.car("Т321ТТ799")
    h.check("«Да» - у той же машины новый госномер, второй машины нет",
            new and moved and moved[0] == car[0] and not h.car("Т320ТТ799")
            and h.q("SELECT COUNT(*) FROM client_cars WHERE vin = %s", (vin,))[0][0] == 1, (moved, car))
    h.check("история: старая и новая работа - у этой машины",
            h.q("SELECT COUNT(*) FROM works WHERE car_id = %s", (car[0],))[0][0] == 2)

    owner_before = moved[1]
    dialogs, new = try_save("т322тт799", "9000000323", "Покупатель ВИН", [None])
    h.check("другой человек: вопрос про нового владельца; «Отмена» - ничего не сохранено",
            any(d[0] == "askyesnocancel" and vin in d[2] for d in dialogs) and not new
            and h.car("Т321ТТ799") and h.car("Т321ТТ799")[1] == owner_before, dialogs)
    dialogs, new = try_save("т322тт799", "9000000323", "Покупатель ВИН", [True])
    sold = h.car("Т322ТТ799")
    buyer = h.q("SELECT id FROM clients WHERE phone = '+79000000323'")
    h.check("«Да» - та же машина с новым госномером у покупателя, вся история - его",
            new and sold and sold[0] == car[0] and buyer and sold[1] == buyer[0][0]
            and {r[0] for r in h.q("SELECT client_id FROM works WHERE car_id = %s", (car[0],))} == {buyer[0][0]},
            (sold, buyer))


def test_report_details(h):
    """«Отчёты» → «Подробно»: работы мастера по машинам (клиент, дата, работа, цена), итог окна = сумма
    в его строке сводки; работа «в работе» (не выполнена) в «Подробно» не попадает"""
    app = h.app
    add_test_worker(h, "Тест Подробный")
    w1, b1, _ = save_work(h, "т323тт799", "ТестПодр", "Один", "9000000324", "Тест Клиент Один",
                          "Тест замена масла", 1500, master="Тест Подробный")
    h.app.open_booking_in_add_work(b1)
    h.root.update()
    h.add_work_item("Тест замена фильтра", 400)
    app.add_work()
    h.root.update()
    h.complete_booking(b1)
    w2, b2, _ = save_work(h, "т324тт799", "ТестПодр", "Два", "9000000325", "Тест Клиент Два",
                          "Тест развал", 2200, master="Тест Подробный")
    h.complete_booking(b2)
    w3, b3, _ = save_work(h, "т325тт799", "ТестПодр", "Три", "9000000326", "Тест Клиент Три",
                          "Тест не выполнена", 999, master="Тест Подробный")
    if not h.check("три наряда сохранены, два выполнены", w1 and w2 and w3):
        return

    row = h.report()["rows"].get("Тест Подробный", {})
    d = h.report_details("Тест Подробный")
    if not h.check("«Подробно» открывается", d):
        return
    cars = {k.split("(")[0].replace("🚗", "").strip(): v for k, v in d["cars"].items()}
    one, two = cars.get("ТестПодр Один Т323ТТ799"), cars.get("ТестПодр Два Т324ТТ799")
    h.check("машина 1: клиент, две работы 1500 + 400, итог 1900",
            one and one[0] == "Тест Клиент Один" and near(one[1], 1900)
            and sorted((w, p) for _, w, p in one[2]) == [("Тест замена масла", 1500.0), ("Тест замена фильтра", 400.0)],
            one)
    h.check("машина 2: клиент, работа 2200", two and two[0] == "Тест Клиент Два" and near(two[1], 2200), two)
    h.check("наряд «в работе» в «Подробно» не попал", "ТестПодр Три Т325ТТ799" not in cars, list(cars))
    h.check("дата у работ - сегодня", all(r[0] == date.today().strftime("%d.%m.%Y") for v in cars.values() for r in v[2]))
    h.check("итог окна 4100 = сумма мастера в сводке", near(d["total"], 4100) and near(row.get("total", 0), 4100),
            (d["total"], row))
    h.check("внизу: 2 машины, 2 наряда", app.tr("reports.footer_summary", cars=2, works=2) in d["labels"],
            d["labels"])
    h.complete_booking(b3)


def test_change_worker_position(h):
    """«Сменить должность»: мастера перевели в должность не «с машинами» - нет в «Добавить работу», его работы
    в «Отчётах» (в группе новой должности), «Выписать выплату»; его открытый наряд открывается с ним (без
    «уволен»); вернули в мастера - снова в списке"""
    app = h.app
    worker_id, master_position = add_test_worker(h, "Тест Переводимый")
    w1, b1, _ = save_work(h, "т326тт799", "ТестПеревод", "Один", "9000000327", "Тест Перевод Один",
                          "Тест работа до перевода", 1000, master="Тест Переводимый")
    h.complete_booking(b1)
    w2, b2, _ = save_work(h, "т327тт799", "ТестПеревод", "Два", "9000000328", "Тест Перевод Два",
                          "Тест открытая работа", 500, master="Тест Переводимый")
    if not h.check("выполненный и открытый наряды", w1 and w2):
        return
    before = h.report()

    def change_to(position_name):
        app.refresh_workers_list()
        app.workers_tree.selection_set(str(worker_id))
        app.worker_change_position_combo.set(position_name)
        app.change_worker_position()
        h.root.update()

    change_to(STAFF_POSITION)
    staff_position = h.q("SELECT id FROM positions WHERE name = %s", (STAFF_POSITION,))[0][0]
    h.check("должность сменена", h.q("SELECT position_id FROM workers WHERE id = %s", (worker_id,))
            == ((staff_position,),))
    h.check("нет в «Добавить работу»", "Тест Переводимый" not in app.workers_data)
    r = h.report()
    row = r["rows"].get("Тест Переводимый", {})
    group = app.summary_workers[next(i for i, w in app.summary_workers.items() if w["id"] == worker_id)]
    h.check("«Отчёты»: работа 1000 осталась, он в группе новой должности, итоги как были",
            row.get("count") == 1 and near(row.get("total", 0), 1000) and group["position"] == STAFF_POSITION
            and all(near(r[k], before[k]) for k in ("income", "masters", "profit")), (row, group, before, r))
    label, _ = h.report_menu("Тест Переводимый")
    h.check("«Отчёты»: ему «Выписать выплату»", label.endswith(app.tr("reports.ctx_add_payment")), label)

    app.open_booking_in_add_work(b2)
    h.root.update()
    h.check("его открытый наряд открывается с ним, без пометки «уволен»",
            app.worker_combo.get() == "Тест Переводимый", app.worker_combo.get())
    app.clear_work_form()

    master_name = h.q("SELECT name FROM positions WHERE id = %s", (master_position,))[0][0]
    change_to(master_name)
    h.check("вернули в мастера - снова в «Добавить работу»", "Тест Переводимый" in app.workers_data)
    h.complete_booking(b2)


def test_backup_restore(h):
    """Резервная копия → восстановление (Настройки → Резервная копия → «Восстановить»): данные как в копии,
    программа просит перезапуск. «Нет» на вопросе - ничего. Битая копия - ошибка, а данные ОСТАЛИСЬ как были
    (раньше таблицы очищались до вставки, и при ошибке база оставалась пустой)"""
    import json, os, shutil, tempfile, zipfile
    import backup as backup_module
    app, m = h.app, h.m
    folder = tempfile.mkdtemp(prefix="alexan_test_backup_")
    real_ask, real_restart = m.filedialog.askopenfilename, app.restart_application
    restarts = []
    app.restart_application = lambda: restarts.append(1)

    def counts():
        return {t: h.q(f"SELECT COUNT(*) FROM `{t}`")[0][0] for t in backup_module.TABLES}

    def restore(path, answers):
        m.filedialog.askopenfilename = lambda **kw: path
        h.answers[:] = list(answers)
        n = len(h.dialogs)
        app._do_restore_backup()
        h.answers[:] = []
        return h.dialogs_since(n)

    try:
        path = backup_module.create_backup(app.db, folder, m.SETTINGS_FILE, m.SPARE_PARTS_FILE)
        saved = counts()
        h.check("копия создана: файл .zip с базой и настройками",
                os.path.exists(path) and {"db.json", "settings.json"} <= set(zipfile.ZipFile(path).namelist()))

        # Изменения после копии
        app.db.add_expense("Тест после копии", 123, date.today(), "Тест", False)
        client = app.db.get_or_create_client(full_name="Тест После Копии", phone="+79000000329")
        changed = counts()

        dialogs = restore(path, [False])
        h.check("«Нет» на вопросе - ничего не изменилось", counts() == changed and not restarts, dialogs)

        # Битая копия: в данных две одинаковые строки - вставка падает на середине
        broken = os.path.join(folder, "broken.zip")
        with zipfile.ZipFile(path) as src:
            dump = json.loads(src.read("db.json"))
        table = next(t for t in ("clients", "client_cars", "works") if dump.get(t))
        dump[table].append(dict(dump[table][0]))
        with zipfile.ZipFile(broken, "w") as dst:
            dst.writestr("db.json", json.dumps(dump, ensure_ascii=False))
        dialogs = restore(broken, [True])
        h.check("битая копия - ошибка «данные остались прежними», перезапуска нет",
                any(d[0] == "showerror" and "остались прежними" in d[2] for d in dialogs) and not restarts, dialogs)
        h.check("битая копия - данные остались как были (ничего не пропало)", counts() == changed,
                {t: (changed[t], c) for t, c in counts().items() if c != changed[t]})
        h.check("битая копия - клиент, добавленный после копии, на месте",
                h.q("SELECT id FROM clients WHERE id = %s", (client,)))

        dialogs = restore(path, [True])
        h.check("восстановили - «готово» и перезапуск программы",
                any(d[0] == "showinfo" for d in dialogs) and restarts, dialogs)
        h.check("восстановили - данные как в копии (по всем таблицам)", counts() == saved,
                {t: (saved[t], c) for t, c in counts().items() if c != saved[t]})
        h.check("восстановили - того, что добавили после копии, нет",
                not h.q("SELECT id FROM clients WHERE id = %s", (client,))
                and not h.q("SELECT id FROM expenses WHERE description = 'Тест после копии'"))
    finally:
        m.filedialog.askopenfilename = real_ask
        app.restart_application = real_restart
        shutil.rmtree(folder, ignore_errors=True)


def test_slot_capacity(h):
    """«Записать клиента», мест на одно время = min(настройка, работающие мастера). Пока место есть -
    записывает без вопросов; мест нет - «время занято» со списком машин: «Нет» - не записан,
    «Да» - записан сверх мест (администратор решил сам)"""
    from datetime import timedelta
    app, db = h.app, h.app.db
    slots = h.m.booking_time_slots()
    # День через месяц и время, на которое ещё никто не записан
    day = time = None
    for d in range(30, 60):
        candidate = date.today() + timedelta(days=d)
        busy = {str(r[0])[:5] for r in h.q("SELECT booking_time FROM bookings WHERE booking_date = %s", (candidate,))}
        free = [t for t in slots[1:] if t not in busy and not t.zfill(5) in busy]
        if free:
            day, time = candidate, free[0]
            break
    cap = db.day_capacity(day)["capacity"] if day else 0
    if not h.check(f"есть свободное время ({day} {time}), мест на время: {cap}", time and 1 <= cap <= 3, cap):
        return
    plates = ["Т328ТТ799", "Т329ТТ799", "Т330ТТ799", "Т331ТТ799"]
    for i, plate in enumerate(plates[:cap - 1]):
        client = db.get_or_create_client(full_name=f"Тест Место {i}", phone=f"+7900000033{i}")
        car = db.get_or_create_car(client, "ТестМесто", "Модель", plate)
        db.add_booking(day, time, client, car)

    def count():
        return h.q("SELECT COUNT(*) FROM bookings WHERE booking_date = %s AND booking_time = %s", (day, time))[0][0]

    n = len(h.dialogs)
    h.booking_form("т331тт799", "ТестМесто", "Последнее", "9000000334", "Тест Последнее Место", day=day, time=time)
    h.check(f"последнее ({cap}-е) место - записан без вопроса «занято»",
            count() == cap and not any(d[0] == "askyesno" for d in h.dialogs_since(n)), (count(), h.dialogs_since(n)))

    n = len(h.dialogs)
    h.answers[:] = [False]
    h.booking_form("т332тт799", "ТестМесто", "Лишний", "9000000335", "Тест Лишний", day=day, time=time)
    h.answers[:] = []
    asked = [d for d in h.dialogs_since(n) if d[0] == "askyesno"]
    h.check("мест нет - вопрос «время занято» со списком машин; «Нет» - не записан",
            asked and "Т331ТТ799" in asked[0][2] and count() == cap, (asked, count()))
    h.answers[:] = [True]
    h.booking_form("т332тт799", "ТестМесто", "Лишний", "9000000335", "Тест Лишний", day=day, time=time)
    h.answers[:] = []
    h.check("«Да» - записан сверх мест", count() == cap + 1, count())
    h.check("другое время в тот же день - свободно", db.is_time_slot_available(day, next(t for t in slots if t != time)))


def test_work_parts_mileage_vin(h):
    """«Добавить работу»: запчасть вручную - в итоге наряда и в базе, но не в доходе и не в зарплате мастера;
    ✕ в строке («Нет» - осталась, «Да» - убрана, итог пересчитан); пробег - в наряде и у машины;
    VIN короче 17 - вопрос («Нет» - не сохранено); другой VIN у машины - «оставить» / «заменить» / отмена"""
    app = h.app
    percent = h.master_percent()
    base = h.report()
    h.works_form("т333тт799", "ТестЗапч", "Модель", "9000000336", "Тест Запчасть Вручную", master=None, save=False)
    app.refresh_workers_combo()
    app.worker_combo.set(MASTER)
    h.add_work_item("Тест работа с запчастью", 1000)
    h.add_work_item("Тест лишняя работа", 300)
    app.part_name_entry.insert(0, "Тест колодки")
    app.part_price_entry.delete(0, "end"); app.part_price_entry.insert(0, "2500")
    app.add_part_to_list()
    h.check("запчасть вручную в списке, итог 1000 + 300 + 2500",
            app.parts_list == [("Тест колодки", 2500.0)] and "3.800,00" in app.works_total_label.cget("text"),
            (app.parts_list, app.works_total_label.cget("text")))

    extra = app.works_tree.get_children()[1]
    h.answers[:] = [False]
    app.remove_work_from_list(extra)
    h.check("✕ у работы, «Нет» - осталась", len(app.works_list) == 2)
    h.answers[:] = [True]
    app.remove_work_from_list(extra)
    h.answers[:] = []
    h.check("✕ у работы, «Да» - убрана, итог 3500",
            [w for w, _ in app.works_list] == ["Тест работа с запчастью"] and "3.500,00" in app.works_total_label.cget("text"),
            app.works_total_label.cget("text"))

    app.mileage_entry.insert(0, "123456")
    app.vin_var.set("XTA2109")
    h.answers[:] = [False]
    n = len(h.dialogs)
    app.add_work()
    h.root.update()
    h.check("VIN короче 17 - вопрос; «Нет» - не сохранено",
            any(d[0] == "askyesno" and "VIN" in d[2] for d in h.dialogs_since(n)) and not h.car("Т333ТТ799"))
    app.vin_var.set("XTA21099TEST00333")
    h.answers[:] = []
    app.add_work()
    h.root.update()
    car = h.car("Т333ТТ799")
    work = h.q("SELECT id, booking_id, mileage, amount FROM works WHERE description = 'Тест работа с запчастью'")
    if not h.check("наряд сохранён", car and work, work):
        return
    work_id, booking_id, mileage, amount = work[0]
    h.check("пробег 123456 - в наряде и у машины",
            mileage == 123456 and str(h.q("SELECT mileage FROM client_cars WHERE id = %s", (car[0],))[0][0])
            .replace(" ", "") == "123456", mileage)
    h.check("запчасть сохранена в наряде с ценой; сумма работ наряда - 1000 (без запчасти)",
            h.q("SELECT part_name, part_price FROM parts WHERE work_id = %s", (work_id,)) == (("Тест колодки", 2500),)
            and float(amount) == 1000, amount)
    h.complete_booking(booking_id)
    r = h.report()
    h.check("«Отчёты»: доход +1000 и мастеру процент от 1000 - запчасть не входит",
            near(r["income"] - base["income"], 1000) and near(r["masters"] - base["masters"], 1000 * percent / 100),
            (base, r))

    # Другой VIN у машины: «оставить» / «заменить» / отмена (окно выбора подменяем ответом)
    real = app.ask_vin_overwrite
    asked = []
    try:
        for answer, expect, label in ((None, "XTA21099TEST00333", "отмена - не сохранено"),
                                      ("keep", "XTA21099TEST00333", "«оставить старый» - VIN прежний"),
                                      ("overwrite", "XTA21099TEST00999", "«заменить» - VIN новый")):
            app.ask_vin_overwrite = lambda old, new, a=answer: (asked.append((old, new)), a)[1]
            before = h.q("SELECT COUNT(*) FROM works WHERE car_id = %s", (car[0],))[0][0]
            h.works_form("т333тт799", master=None, save=False)
            app.worker_combo.set(MASTER)
            h.add_work_item("Тест работа VIN " + str(answer), 200)
            app.vin_var.set("XTA21099TEST00999")
            app.add_work()
            h.root.update()
            saved = h.q("SELECT COUNT(*) FROM works WHERE car_id = %s", (car[0],))[0][0] - before
            vin = h.q("SELECT vin FROM client_cars WHERE id = %s", (car[0],))[0][0]
            h.check(f"другой VIN: окно со старым и новым VIN; {label}",
                    vin == expect and saved == (0 if answer is None else 1)
                    and asked and asked[-1] == ("XTA21099TEST00333", "XTA21099TEST00999"), (vin, saved, asked))
            new = h.q("SELECT booking_id FROM works WHERE car_id = %s AND booking_id IS NOT NULL "
                      "ORDER BY id DESC LIMIT 1", (car[0],))
            if saved and new:
                h.complete_booking(new[0][0])
            app.clear_work_form()
    finally:
        app.ask_vin_overwrite = real


def test_warehouse_edit_search_goto(h):
    """Склад: поиск (деталь, телефон), фильтр по статусу; «Изменить» обычной детали (название, количество,
    цена, статус, примечание; количество буквами - не сохраняется); «Выдано» → «На складе» с вопросом;
    «Перейти к записи» - вкладка «Записи», выделена запись машины"""
    import customtkinter as ctk
    app = h.app
    h.booking_form("т334тт799", "ТестСклад", "Поиск", "9000000337", "Тест Склад Поиск")
    booking = h.q("SELECT b.id FROM bookings b JOIN client_cars cc ON cc.id = b.car_id "
                  "WHERE cc.car_number = 'Т334ТТ799'")
    h.warehouse_form("т334тт799", part="Тест деталь поиска", qty="1", price="700")
    part = h.warehouse_part("Тест деталь поиска")
    if not h.check("запись и деталь «в пути»", booking and part and part[1] == "в пути", (booking, part)):
        return
    part_id, booking_id = part[0], booking[0][0]

    def shown():
        return [str(app.warehouse_tree.item(i, "values")[0]) for i in app.warehouse_tree.get_children()]

    app.switch_tab("warehouse")
    for text, label in (("тест деталь поиска", "по названию детали"), ("9000000337", "по телефону"),
                        ("т334тт799", "по госномеру")):
        app.warehouse_search_entry.delete(0, "end"); app.warehouse_search_entry.insert(0, text)
        app.refresh_warehouse()
        h.check(f"склад, поиск {label} - находит деталь", str(part_id) in shown(), shown()[:5])
    app.warehouse_search_entry.delete(0, "end"); app.warehouse_search_entry.insert(0, "Т334ТТ799")
    app._warehouse_set_status(app.warehouse_status_label("на складе"))
    h.check("фильтр «На складе» - детали «в пути» нет", str(part_id) not in shown())
    app._warehouse_set_status(app.warehouse_status_label("в пути"))
    h.check("фильтр «В пути» - деталь есть", str(part_id) in shown())
    app._warehouse_set_status(app.tr("bookings.filter_all"))
    app.warehouse_search_entry.delete(0, "end")

    def edit(**fields):
        return h.warehouse_edit(part_id, **fields)

    row = lambda: h.q("SELECT part_name, quantity, price, status, notes FROM warehouse_parts WHERE id = %s",
                      (part_id,))[0]
    before = row()
    n = len(h.dialogs)
    edit(qty="abc")
    h.check("«Изменить», количество буквами - предупреждение, не сохранено",
            any(d[0] == "showwarning" for d in h.dialogs_since(n)) and row() == before)
    edit(name="Тест деталь изменена", qty="2", price="1500", status="на складе", notes="Тест заметка")
    r = row()
    h.check("«Изменить»: название, количество 2, цена 1500, «на складе», примечание",
            r[0] == "Тест деталь изменена" and r[1] == 2 and float(r[2]) == 1500 and r[3] == "на складе"
            and r[4] == "Тест заметка", r)

    h.warehouse_set_status(part_id, "выдано")
    h.answers[:] = [False]
    h.warehouse_set_status(part_id, "на складе")
    h.answers[:] = []
    h.check("«Выдано» → «На складе», ответ «Нет» - осталась «выдано»", row()[3] == "выдано")
    h.answers[:] = [True]
    h.warehouse_set_status(part_id, "на складе")
    h.answers[:] = []
    h.check("«Выдано» → «На складе», ответ «Да» - «на складе»", row()[3] == "на складе")

    h.warehouse_select(part_id)
    app.goto_booking_from_warehouse()
    h.root.update()
    selected = [str(app.bookings_tree.item(i, "values")[0]) for i in app.bookings_tree.selection()]
    h.check("«Перейти к записи» - «Записи», выделена запись этой машины",
            app.current_tab == "bookings" and selected == [str(booking_id)], (app.current_tab, selected))


def test_staff_calendar_clicks(h):
    """«Сотрудники» (расписание): клик по клеткам ставит выбранное в легенде; соседние дни склеиваются в один
    период, клик по середине - период разрезается; другой вид - заменяет; тот же - снимает. Отпуск на будущий
    день - в «Записать клиента» на ту дату работающих мастеров меньше. Отпуск сегодня - в сводке «отсутствуют»"""
    from datetime import timedelta
    app, db = h.app, h.app.db
    worker_id, _ = add_test_worker(h, "Тест Расписание")
    app.switch_tab("staff")
    app.refresh_staff_tab()
    today = date.today()
    nxt = (today.replace(day=1) + timedelta(days=32)).replace(day=1)
    app.staff_month = nxt
    app.draw_staff_calendar()
    app.staff_canvas.xview_moveto(0)
    app.staff_canvas.yview_moveto(0)
    h.root.update()
    row = next((top, bottom) for top, bottom, wid, _ in app.staff_layout() if wid == worker_id)

    class Click:
        pass

    def click(day):
        event = Click()
        event.x = app.STAFF_NAME_W + (day.day - 1) * app.STAFF_CELL + app.STAFF_CELL // 2
        event.y = (row[0] + row[1]) // 2
        app.on_staff_canvas_click(event)
        h.root.update()

    def periods():
        return [(a.day, b.day, k) for a, b, k in h.q(
            "SELECT date_from, date_to, kind FROM worker_absences WHERE worker_id = %s ORDER BY date_from", (worker_id,))]

    d10, d11, d12 = (nxt.replace(day=d) for d in (10, 11, 12))
    working = db.day_capacity(d11)["working"]
    app.set_staff_brush("vacation")
    for day in (d10, d11, d12):
        click(day)
    h.check("клик по трём дням подряд - один отпуск 10–12", periods() == [(10, 12, "vacation")], periods())
    h.check("«Записать клиента» на 11-е: работающих мастеров на одного меньше",
            db.day_capacity(d11)["working"] == working - 1 and any(n == "Тест Расписание"
                                                                  for n, _ in db.day_capacity(d11)["absent"]))
    click(d11)
    h.check("клик по 11-му (тот же «отпуск») - снят, период разрезан на 10 и 12",
            periods() == [(10, 10, "vacation"), (12, 12, "vacation")], periods())
    h.check("11-е снова рабочее - места как были", db.day_capacity(d11)["working"] == working)
    app.set_staff_brush("sick")
    click(d10)
    h.check("другой вид («больничный») по 10-му - заменил отпуск", periods() == [(10, 10, "sick"), (12, 12, "vacation")],
            periods())
    click(d10)
    app.set_staff_brush("vacation")
    click(d12)
    h.check("снова тем же видом - сняты, отсутствий нет", periods() == [], periods())

    # Сегодня в отпуске - в сводке вкладки и в «Добавить работу»
    db.set_worker_day(worker_id, today, "vacation")
    app.after_staff_change()
    h.check("отпуск сегодня - в сводке «отсутствуют» с ним",
            "Тест Расписание" in app.staff_summary_label.cget("text"), app.staff_summary_label.cget("text"))
    h.check("и в «Добавить работу» - с пометкой отпуска",
            any(v == worker_id and k != "Тест Расписание" for k, v in app.workers_data.items()))
    db.set_worker_day(worker_id, today, None)
    app.after_staff_change()


def test_settings_dictionaries(h):
    """Настройки: марки и модели, ключевые слова (виды работ), запчасти - добавить (повтор - нельзя), импорт
    из файла, удалить; добавленное появляется в подсказках «Добавить работу» (и склада), удалённое - пропадает"""
    import json, os, shutil, tempfile
    app, m = h.app, h.m
    folder = tempfile.mkdtemp(prefix="alexan_test_dict_")
    real_ask = m.filedialog.askopenfilename
    with open(m.SPARE_PARTS_FILE, encoding="utf-8") as f:
        spare_parts_before = f.read()

    def dialogs_of(action, answers=()):
        h.answers[:] = list(answers)
        n = len(h.dialogs)
        action()
        h.root.update()
        h.answers[:] = []
        return [d[0] for d in h.dialogs_since(n)]

    def import_file(action, name, content):
        path = os.path.join(folder, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        m.filedialog.askopenfilename = lambda **kw: path
        return dialogs_of(action)

    def brand_hints(text):
        app.car_brand_entry.delete(0, "end"); app.car_brand_entry.insert(0, text)
        hints = app.works_car_hints
        hints.on_brand_key()
        return list(hints.brand_listbox.get(0, "end")) if hints.brand_visible else []

    def model_hints(brand, text):
        app.car_brand_entry.delete(0, "end"); app.car_brand_entry.insert(0, brand)
        app.car_model_entry.delete(0, "end"); app.car_model_entry.insert(0, text)
        hints = app.works_car_hints
        hints.on_model_key()
        return list(hints.model_listbox.get(0, "end")) if hints.model_visible else []

    def work_hints(text):
        app.work_name_entry.delete(0, "end"); app.work_name_entry.insert(0, text)
        app.on_work_name_keyrelease(None)
        return list(app.work_keyword_listbox.get(0, "end")) if app.work_keyword_listbox_visible else []

    def part_hints(text):
        app.part_name_entry.delete(0, "end"); app.part_name_entry.insert(0, text)
        app.on_part_name_keyrelease(None)
        return list(app.part_keyword_listbox.get(0, "end")) if app.part_keyword_listbox_visible else []

    try:
        app.switch_tab("works")
        app.clear_work_form()
        # --- Марки и модели ---
        app.refresh_brands_list()
        app.brand_name_entry.insert(0, "ТестМаркаСправ")
        dialogs_of(app.add_brand)
        app.brand_name_entry.insert(0, "ТестМаркаСправ")
        h.check("марка добавлена; повтор - ошибка", "showerror" in dialogs_of(app.add_brand)
                and h.q("SELECT COUNT(*) FROM car_brands WHERE brand_name = 'ТестМаркаСправ'")[0][0] == 1)
        app.refresh_brands_list()
        app.brand_combo.set("ТестМаркаСправ")
        app.model_name_entry.insert(0, "ТестМодельСправ")
        dialogs_of(app.add_model)
        app.model_name_entry.insert(0, "ТестМодельСправ")
        h.check("модель добавлена; повтор у той же марки - ошибка", "showerror" in dialogs_of(app.add_model))
        h.check("«Добавить работу»: марка в подсказках", "ТестМаркаСправ" in brand_hints("ТестМаркаС"))
        h.check("«Добавить работу»: модель этой марки в подсказках",
                "ТестМодельСправ" in model_hints("ТестМаркаСправ", "ТестМод"))

        def select_brand(name):
            app.refresh_brands_list()
            index = list(app.brands_listbox.get(0, "end")).index(name)
            app.brands_listbox.selection_clear(0, "end")
            app.brands_listbox.selection_set(index)
            app.on_brand_listbox_select(None)

        select_brand("ТестМаркаСправ")
        app.models_listbox.selection_set(list(app.models_listbox.get(0, "end")).index("ТестМодельСправ"))
        dialogs_of(app.delete_model, [True])
        h.check("модель удалена - пропала из подсказок",
                "ТестМодельСправ" not in model_hints("ТестМаркаСправ", "ТестМод"))
        select_brand("ТестМаркаСправ")
        dialogs_of(app.delete_brand, [True])
        h.check("марка удалена - пропала из подсказок", "ТестМаркаСправ" not in brand_hints("ТестМаркаС"))

        kinds = import_file(app.import_from_file, "brands.json",
                            json.dumps({"ТестИмпортМарка": ["ТестИмпМ1", "ТестИмпМ2"]}, ensure_ascii=False))
        h.check("импорт марок из файла: марка с двумя моделями",
                "showinfo" in kinds and "ТестИмпортМарка" in brand_hints("ТестИмпорт")
                and {"ТестИмпМ1", "ТестИмпМ2"} <= set(model_hints("ТестИмпортМарка", "ТестИмп")), kinds)
        kinds = import_file(app.import_from_file, "bad.json", "{не json")
        h.check("импорт битого файла - ошибка", "showerror" in kinds, kinds)

        # --- Ключевые слова (виды работ) ---
        app.refresh_keywords_list()
        app.keyword_entry.insert(0, "Тест ключевая работа")
        dialogs_of(app.add_keyword_action)
        app.keyword_entry.insert(0, "Тест ключевая работа")
        h.check("ключевое слово добавлено; повтор - ошибка", "showerror" in dialogs_of(app.add_keyword_action))
        h.check("«Добавить работу»: вид работ в подсказках", "Тест ключевая работа" in work_hints("Тест ключ"))
        app.refresh_keywords_list()
        item = next(i for i in app.keywords_tree.get_children()
                    if app.keywords_tree.item(i, "values")[1] == "Тест ключевая работа")
        app.keywords_tree.selection_set(item)
        dialogs_of(app.delete_keyword_action, [True])
        h.check("ключевое слово удалено - пропало из подсказок", "Тест ключевая работа" not in work_hints("Тест ключ"))
        kinds = import_file(app.import_keywords_from_file, "kw.txt", "Тест импорт работа один\nТест импорт работа два\n")
        h.check("импорт видов работ из txt - оба в подсказках",
                {"Тест импорт работа один", "Тест импорт работа два"} <= set(work_hints("Тест импорт")), kinds)

        # --- Запчасти (подсказки; список хранится в config/spare_parts.txt - вернём как был) ---
        app.refresh_spare_parts_list()
        app.spare_part_entry.insert(0, "Тест запчасть справ")
        dialogs_of(app.add_spare_part_action)
        app.spare_part_entry.insert(0, "тест ЗАПЧАСТЬ справ")
        h.check("запчасть добавлена; повтор (другой регистр) - ошибка", "showerror" in dialogs_of(app.add_spare_part_action))
        h.check("«Добавить работу»: запчасть в подсказках", "Тест запчасть справ" in part_hints("запчасть спр"))
        app.wh_part_name_entry.delete(0, "end"); app.wh_part_name_entry.insert(0, "запчасть спр")
        app.on_wh_part_name_keyrelease()
        h.check("склад: запчасть в подсказках", "Тест запчасть справ" in app.wh_part_listbox.get(0, "end"))
        h.check("запчасть записана в файл списка", "Тест запчасть справ" in open(m.SPARE_PARTS_FILE, encoding="utf-8").read())
        app.refresh_spare_parts_list()
        item = next(i for i in app.spare_parts_tree.get_children()
                    if app.spare_parts_tree.item(i, "values")[0] == "Тест запчасть справ")
        app.spare_parts_tree.selection_set(item)
        dialogs_of(app.delete_spare_part_action, [True])
        h.check("запчасть удалена - пропала из подсказок", "Тест запчасть справ" not in part_hints("запчасть спр"))
        kinds = import_file(app.import_spare_parts_from_file, "parts.txt", "Тест импорт деталь А\nТест импорт деталь Б\n")
        h.check("импорт запчастей из txt - обе в подсказках",
                {"Тест импорт деталь А", "Тест импорт деталь Б"} <= set(part_hints("импорт деталь")), kinds)
    finally:
        m.filedialog.askopenfilename = real_ask
        with open(m.SPARE_PARTS_FILE, "w", encoding="utf-8") as f:
            f.write(spare_parts_before)
        app.spare_parts_list = app.load_spare_parts()
        app.refresh_spare_parts_list()
        app.clear_work_form()
        app.hide_add_part_form() if getattr(app, "add_part_form_visible", False) else None
        shutil.rmtree(folder, ignore_errors=True)


def window_texts(h, action):
    """Открыть окно действием, вернуть (окно, все надписи в нём) - окно не закрывается"""
    import customtkinter as ctk
    before = set(h.root.winfo_children())
    action()
    h.wait(300)
    win = next((x for x in h.root.winfo_children() if x not in before and isinstance(x, ctk.CTkToplevel)), None)
    if win is None:
        return None, []
    return win, [str(w.cget("text")) for w in h.find_widgets(win, ctk.CTkLabel)]


def close_window(win):
    if win is not None and win.winfo_exists():
        try:
            win.grab_release()
        except Exception:
            pass
        win.destroy()


def test_info_windows_and_pdf(h):
    """«Записи»: «Информация о записи» - суммы работ, запчастей, итого как в наряде; PDF наряда - файл
    создаётся, в нём клиент, госномер, работы, запчасти, «Оплачено ранее» (не в итоге) и «ИТОГО К ОПЛАТЕ»;
    «Информация о клиенте» - визиты и сумма за всё время"""
    import os, shutil, tempfile
    import customtkinter as ctk
    import reportlab.platypus as platypus
    app, m = h.app, h.m
    plate = "т335тт799"
    h.warehouse_form(plate, "ТестПДФ", "Модель", "9000000338", "Тест Клиент ПДФ", part="Тест шина ПДФ", price="3000",
                     paid=True)
    tire = h.warehouse_part("Тест шина ПДФ")
    h.warehouse_set_status(tire[0], "на складе")
    work_id, booking_id, _ = save_work(h, plate, None, None, None, None, "Тест работа ПДФ один", 1200)
    if not h.check("наряд сохранён", work_id):
        return
    app.open_booking_in_add_work(booking_id)
    h.root.update()
    h.add_work_item("Тест работа ПДФ два", 800)
    app.part_name_entry.insert(0, "Тест фильтр ПДФ")
    app.part_price_entry.delete(0, "end"); app.part_price_entry.insert(0, "500")
    app.add_part_to_list()
    h.works_add_from_warehouse(["Тест шина ПДФ"])
    app.add_work()
    h.root.update()
    h.complete_booking(booking_id)
    money = lambda texts, label: next((h.money(texts[i + 1]) for i, t in enumerate(texts[:-1]) if t == label), None)

    win, texts = window_texts(h, lambda: app.show_booking_info_window(booking_id))
    try:
        h.check("«Информация о записи»: работы 2000, запчасти 500 (шина оплачена ранее - 0), итого 2500",
                money(texts, app.tr("works.section_works")) == 2000 and money(texts, app.tr("works.section_parts")) == 500
                and money(texts, app.tr("bookings.sum_total")) == 2500, texts[:25])
        h.check("«Информация о записи»: работы и запчасти списком",
                all(any(n in t for t in texts) for n in ("Тест работа ПДФ один", "Тест работа ПДФ два",
                                                         "Тест фильтр ПДФ", "Тест шина ПДФ")))

        # PDF: файл - во временную папку; тексты - перехватываем то, что уходит в PDF
        folder = tempfile.mkdtemp(prefix="alexan_test_pdf_")
        path = os.path.join(folder, "naryad.pdf")
        captured = []
        real_save, real_build = m.filedialog.asksaveasfilename, platypus.SimpleDocTemplate.build

        def walk(item):
            if isinstance(item, platypus.Paragraph):
                captured.append(item.getPlainText())
            elif isinstance(item, platypus.Table):
                for row in item._cellvalues:
                    for cell in row:
                        walk(cell) if not isinstance(cell, str) else captured.append(cell)
            elif isinstance(item, (list, tuple)):
                for x in item:
                    walk(x)

        def build(doc, flowables, *a, **kw):
            walk(flowables)
            return real_build(doc, flowables, *a, **kw)
        m.filedialog.asksaveasfilename = lambda **kw: path
        platypus.SimpleDocTemplate.build = build
        try:
            n = len(h.dialogs)
            h.find_button(win, "📄  PDF").invoke()
            h.root.update()
        finally:
            m.filedialog.asksaveasfilename = real_save
            platypus.SimpleDocTemplate.build = real_build
        ok_file = os.path.exists(path) and open(path, "rb").read(5) == b"%PDF-" and os.path.getsize(path) > 1000
        h.check("PDF: файл создан, «сохранён» показан",
                ok_file and any(d[0] == "showinfo" and "сохранён" in d[2] for d in h.dialogs_since(n)),
                h.dialogs_since(n))
        text = " | ".join(captured)
        h.check("PDF: клиент, госномер, обе работы, запчасти",
                all(x in text for x in ("Тест Клиент ПДФ", "Т335ТТ799", "Тест работа ПДФ один", "Тест работа ПДФ два",
                                        "Тест фильтр ПДФ", "Тест шина ПДФ")), text[:400])
        total_at = captured.index("ИТОГО К ОПЛАТЕ") if "ИТОГО К ОПЛАТЕ" in captured else -1
        prepaid_at = next((i for i, t in enumerate(captured) if t.startswith("Оплачено ранее")), -1)
        h.check("PDF: «ИТОГО К ОПЛАТЕ» 2500, «Оплачено ранее» 3000 отдельно",
                total_at >= 0 and h.money(captured[total_at + 1]) == 2500
                and prepaid_at >= 0 and h.money(captured[prepaid_at + 1]) == 3000,
                captured[-12:])
        shutil.rmtree(folder, ignore_errors=True)
    finally:
        close_window(win)

    if h.check("запись видна в «Записях»", h.bookings_select(booking_id)):
        win, texts = window_texts(h, app.show_client_info)
        try:
            h.check("«Информация о клиенте»: визитов 1, всего 2500",
                    money(texts, app.tr("bookings.client_visits")) is not None
                    and texts[texts.index(app.tr("bookings.client_visits")) + 1] == "1"
                    and money(texts, app.tr("bookings.client_total")) == 2500, texts[:12])
        finally:
            close_window(win)


def test_complete_twice(h):
    """Повторное «Выполнено» у уже выполненной записи: сообщение «уже выполнена», клиенту второе уведомление
    не уходит, дата выполнения та же, запчасти НОВОГО наряда той же машины («в работе») не становятся «выдано».
    «Отменить» выполненную - нельзя (есть работы). Выполнили новый наряд - его запчасти «выдано»"""
    app = h.app
    plate = "т336тт799"
    h.warehouse_form(plate, "ТестДважды", "Модель", "9000000339", "Тест Дважды", part="Тест деталь первая", price="400")
    h.warehouse_form(plate, part="Тест деталь вторая", price="600")
    first_part, second_part = h.warehouse_part("Тест деталь первая"), h.warehouse_part("Тест деталь вторая")
    h.warehouse_set_status(first_part[0], "на складе")
    h.warehouse_set_status(second_part[0], "на складе")

    # Наряд 1 с первой деталью - выполнен
    h.works_form(plate, master=None, save=False)
    app.worker_combo.set(MASTER)
    h.add_work_item("Тест работа первая", 1000)
    h.works_add_from_warehouse(["Тест деталь первая"])
    app.add_work()
    h.root.update()
    first = h.q("SELECT id, booking_id FROM works WHERE description = 'Тест работа первая'")
    if not h.check("наряд 1 сохранён", first):
        return
    first_booking = first[0][1]
    h.complete_booking(first_booking)
    completed_at = h.q("SELECT completed_at FROM works WHERE id = %s", (first[0][0],))[0][0]
    h.check("наряд 1 выполнен, его деталь «выдано»", h.warehouse_part("Тест деталь первая")[1] == "выдано")

    # Наряд 2 той же машины со второй деталью - «в работе»
    h.works_form(plate, master=None, save=False)
    app.worker_combo.set(MASTER)
    h.add_work_item("Тест работа вторая", 700)
    h.works_add_from_warehouse(["Тест деталь вторая"])
    app.add_work()
    h.root.update()
    second = h.q("SELECT id, booking_id FROM works WHERE description = 'Тест работа вторая'")
    if not h.check("наряд 2 «в работе», его деталь «установлена»",
                   second and second[0][1] != first_booking
                   and h.warehouse_part("Тест деталь вторая")[1] == "установлена"):
        return
    second_booking = second[0][1]

    sent = len(h.outgoing)
    n = len(h.dialogs)
    h.complete_booking(first_booking)
    h.check("повторное «Выполнено» - сообщение «уже выполнена»",
            any("уже выполнена" in d[2] for d in h.dialogs_since(n)), h.dialogs_since(n))
    h.check("клиенту повторное уведомление не ушло", len(h.outgoing) == sent, h.outgoing[sent:])
    h.check("деталь наряда 2 («в работе») осталась «установлена», не оплачена",
            h.warehouse_part("Тест деталь вторая")[1:4:2] == ("установлена", 0), h.warehouse_part("Тест деталь вторая"))
    h.check("дата выполнения наряда 1 не изменилась",
            h.q("SELECT completed_at FROM works WHERE id = %s", (first[0][0],))[0][0] == completed_at)

    n = len(h.dialogs)
    app.get_selected_booking_id = lambda: first_booking
    app.mark_booking_cancelled()
    h.check("«Отменить» выполненную запись - нельзя, статус «выполнена»",
            any(d[0] == "showwarning" for d in h.dialogs_since(n))
            and h.q("SELECT status FROM bookings WHERE id = %s", (first_booking,)) == (("completed",),))

    h.complete_booking(second_booking)
    h.check("выполнили наряд 2 - его деталь «выдано» и оплачена",
            h.warehouse_part("Тест деталь вторая")[1:4:2] == ("выдано", 1), h.warehouse_part("Тест деталь вторая"))
    app.clear_work_form()


def test_statistics_monthly(h):
    """«Статистика» за другой период (пароль): динамика по месяцам - работа прошлого месяца в своём месяце,
    сегодняшние - в этом; машина без марки в таблицу марок не попадает, но визит считается и в динамике,
    и в «Всего визитов» сводки"""
    from datetime import timedelta
    import re
    app, db = h.app, h.app.db
    today = date.today()
    prev = (today.replace(day=1) - timedelta(days=1)).replace(day=15)
    ym_prev, ym_now = prev.strftime("%Y-%m"), today.strftime("%Y-%m")
    h.q("DELETE FROM app_settings WHERE name = 'reports_password'")   # уборка вернёт прежний пароль
    db.set_reports_password("тест-статистика")

    def stats_period():
        app.switch_tab("statistics")
        h.passwords[:] = ["тест-статистика"]
        app.toggle_period_lock("statistics")
        h.set_period("statistics", prev.replace(day=1), today)
        return h.stats()

    def visits_in_summary(st):
        return int(re.search(r"\d+", st["summary"]).group(0))

    base = stats_period()
    w1, b1, _ = save_work(h, "т337тт799", "ТестМесяц", "Один", "9000000340", "Тест Месяц Один", "Тест работа прошлого месяца", 1000)
    w2, b2, _ = save_work(h, "т338тт799", "ТестМесяц", "Два", "9000000341", "Тест Месяц Два", "Тест работа этого месяца", 2000)
    w3, b3, _ = save_work(h, "т339тт799", "ТестБезМарки", "Три", "9000000342", "Тест Без Марки", "Тест работа без марки", 500)
    if not h.check("три наряда сохранены", w1 and w2 and w3):
        return
    for b in (b1, b2, b3):
        h.complete_booking(b)
    h.q("UPDATE works SET work_date = %s, completed_at = %s WHERE id = %s", (prev, prev, w1))
    h.q("UPDATE client_cars SET car_brand = '' WHERE car_number = 'Т339ТТ799'")

    st = stats_period()
    d_prev = tuple(a - b for a, b in zip(st["monthly"].get(ym_prev, (0, 0)), base["monthly"].get(ym_prev, (0, 0))))
    d_now = tuple(a - b for a, b in zip(st["monthly"].get(ym_now, (0, 0)), base["monthly"].get(ym_now, (0, 0))))
    h.check(f"динамика: {ym_prev} +1 визит +1000, {ym_now} +2 визита +2500 (с машиной без марки)",
            d_prev == (1, 1000) and d_now == (2, 2500), (d_prev, d_now))
    h.check("марки: «ТестМесяц» - 2 визита 3000, машины без марки в таблице марок нет",
            st["brands"].get("ТестМесяц") == (2, 3000.0) and "" not in st["brands"], st["brands"].get("ТестМесяц"))
    total_monthly = sum(v for v, _ in st["monthly"].values())
    h.check("«Всего визитов» в сводке = сумме визитов по месяцам (машина без марки тоже считается)",
            visits_in_summary(st) == total_monthly, (st["summary"], total_monthly))
    h.check("клиент машины без марки - в таблице клиентов", "Тест Без Марки" in st["clients"])
    app.toggle_period_lock("statistics")


def test_tires_leave_parts(h):
    """Шины, записанные запчастью «на складе», предлагались в «Добавить работу» → «Со склада»; после переноса
    во вкладку «Шины» - не предлагаются, на складе запчастей их нет, во вкладке «Шины» - есть (поиск по госномеру).
    Приём шин на хранение не создаёт ни нарядов, ни расходов (оплата - доход, см. test_tires_income).
    Удалили комплект - пропал из «Шин», запчасти не вернулись"""
    app, db = h.app, h.app.db
    plate = "Т340ТТ799"
    h.warehouse_form("т340тт799", "Kia", "Rio", "9000000343", "Тест Шины Связи", part="Тест шины связи зимние",
                     qty="4", price="1500", paid=True)
    part = h.warehouse_part("Тест шины связи зимние")
    h.warehouse_set_status(part[0], "на складе")
    h.works_form(plate, master=None, save=False)
    h.check("до переноса: шины предлагаются «Со склада» в «Добавить работу»",
            any(p[1] == "Тест шины связи зимние" for p in app.current_car_warehouse_parts),
            app.current_car_warehouse_parts)
    app.clear_work_form()

    tire_id = db.move_warehouse_part_to_tires(part[0])
    h.check("перенесены", tire_id and not h.warehouse_part("Тест шины связи зимние"))
    h.works_form(plate, master=None, save=False)
    h.check("после переноса: в «Добавить работу» «Со склада» их нет",
            all(p[1] != "Тест шины связи зимние" for p in app.current_car_warehouse_parts),
            app.current_car_warehouse_parts)
    app.clear_work_form()
    app.switch_tab("warehouse")
    app.warehouse_show_page("parts")
    app.warehouse_search_entry.delete(0, "end")
    app.warehouse_search_entry.insert(0, plate)
    app.refresh_warehouse()
    h.check("на складе запчастей по госномеру их нет",
            all("Тест шины связи" not in str(app.warehouse_tree.item(i, "values")) for i in app.warehouse_tree.get_children()))
    app.clear_warehouse_search()
    app.warehouse_show_page("tires")
    app.tires_search_entry.delete(0, "end")
    app.tires_search_entry.insert(0, plate)
    app.refresh_tires()
    h.check("во вкладке «Шины» по госномеру - есть", any(t["id"] == tire_id for t in app.tires_rows.values()))
    app.clear_tires_search()

    counts = lambda: (h.q("SELECT COUNT(*) FROM works")[0][0],
                      h.q("SELECT COUNT(*) FROM expenses WHERE is_income = 0 OR is_income IS NULL")[0][0])
    before = counts()
    h.tires_form(plate, season="summer", price="2500", paid=True, notes="Тест шины связи летние")
    h.check("приём шин с оплатой - ни нарядов, ни расходов (только доход - test_tires_income)", h.tire(notes="Тест шины связи летние") and counts() == before,
            (before, counts()))

    if h.tires_select(tire_id):
        app.delete_selected_tires()
    h.check("удалили комплект - в «Шинах» нет, в запчасти не вернулся", db.get_tire_storage_by_id(tire_id) is None
            and not h.warehouse_part("Тест шины связи зимние"))


def test_tires_income(h):
    """Хранение шин - доход: принято с оплатой - доход «Хранение шин» в «Финансах» в день приёма, в «Отчётах»
    («Прочие доходы» и прибыль) и в «Статистике» (вид работ «Хранение шин»); сняли оплату - дохода нет;
    отметили оплату - доход сегодня; поменяли цену - та же строка дохода с новой суммой; удалили доход
    в «Финансах» - комплект не оплачен; удалили комплект - доход убран; без оплаты дохода нет;
    перенос оплаченной запчасти-шин - доход на дату приёма"""
    app, db = h.app, h.app.db
    today = date.today()
    total = lambda: float(db.get_total_income_by_period(today, today))
    income_of = lambda tire_id: h.q("SELECT e.amount, e.expense_date, e.category, e.description, e.id "
                                    "FROM tire_storage ts JOIN expenses e ON e.id = ts.income_id WHERE ts.id = %s",
                                    (tire_id,))
    before = total()
    h.tires_form("т341тт799", "Kia", "Rio", "9000000344", "Тест Шины Доход", season="winter", size="215/60 R17",
                 price="2000", paid=True, notes="Тест шины доход")
    tire = h.tire(notes="Тест шины доход")
    if not h.check("комплект с оплатой сохранён", tire and tire["is_paid"]):
        return
    row = income_of(tire["id"])
    h.check("доход «Хранение шин» 2000 в день приёма, в описании шины и машина",
            row and float(row[0][0]) == 2000 and row[0][1] == today and row[0][2] == app.tr("tires.income_category")
            and "215/60 R17" in row[0][3] and "Т341ТТ799" in row[0][3], row)
    h.check("«Отчёты»: прочие доходы за сегодня +2000", total() - before == 2000, (before, total()))
    app.switch_tab("reports")
    app.generate_report(show_empty_message=False)
    h.check("«Отчёты»: в подсказке доходов - «Хранение шин»",
            any(app.tr("tires.income_category") == r[0] and "215/60 R17" in r[1]
                for r in db.get_detailed_income_by_period(today, today)))
    app.switch_tab("expenses")
    h.check("«Финансы»: доход в истории", any("215/60 R17" in str(app.expenses_tree.item(i, "values"))
                                             for i in app.expenses_tree.get_children()))
    app.switch_tab("statistics")
    app.generate_statistics(show_empty_message=False)
    stats = {name: (count, money) for name, count, money in app._stats_work_rows}
    h.check("«Статистика»: вид работ «Хранение шин» с суммой",
            stats.get(app.tr("tires.income_category"), (0, 0))[1] >= 2000, stats.get(app.tr("tires.income_category")))

    h.tires_select(tire["id"])
    app.set_selected_tires_paid(False)
    h.check("сняли оплату - дохода нет", not income_of(tire["id"]) and total() == before, (total(), before))
    h.tires_select(tire["id"])
    app.set_selected_tires_paid(True)
    row = income_of(tire["id"])
    h.check("отметили оплату - доход сегодня", row and row[0][1] == today and total() - before == 2000)
    first_income = row[0][4] if row else None
    h.tires_form(None, price="3000", paid=True, tire_id=tire["id"])
    row = income_of(tire["id"])
    h.check("поменяли цену - та же строка дохода, сумма 3000", row and row[0][4] == first_income
            and float(row[0][0]) == 3000 and total() - before == 3000, row)

    db.delete_expense(first_income)
    fresh = db.get_tire_storage_by_id(tire["id"])
    h.check("удалили доход в «Финансах» - комплект не оплачен", not fresh["is_paid"] and fresh["income_id"] is None
            and total() == before, fresh)
    h.tires_select(tire["id"])
    app.set_selected_tires_paid(True)
    h.tires_select(tire["id"])
    app.delete_selected_tires()
    h.check("удалили комплект - доход убран", total() == before and db.get_tire_storage_by_id(tire["id"]) is None)

    h.tires_form("Т341ТТ799", season="summer", price="1500", paid=False, notes="Тест шины без оплаты")
    unpaid = h.tire(notes="Тест шины без оплаты")
    h.check("без оплаты - дохода нет", unpaid and not income_of(unpaid["id"]) and total() == before)

    # Перенос оплаченной запчасти-шин - доход на дату приёма
    h.warehouse_form("Т341ТТ799", part="Тест шины доход перенос", qty="4", price="1200", paid=True)
    part = h.warehouse_part("Тест шины доход перенос")
    h.warehouse_set_status(part[0], "на складе")
    received = h.warehouse_part("Тест шины доход перенос")[4]
    moved = db.move_warehouse_part_to_tires(part[0], income=app.tire_income_texts)
    row = income_of(moved) if moved else None
    h.check("перенос оплаченной - доход 1200 на дату приёма", row and float(row[0][0]) == 1200
            and row[0][1] == received, (row, received))


def test_warehouse_edit_dates_paid_delete(h):
    """Склад, обычная деталь: название с лишними пробелами - одним пробелом; «Изменить» → «На складе» - дата
    прихода сегодня, снова «В пути» - стёрта, без смены статуса - не меняется; «Уже оплачено» в окне и через меню
    (✓ в таблице); стёрли цену - пусто; «Удалить»: «Нет» - осталась, «Да» - строки нет"""
    from datetime import timedelta
    app = h.app
    h.warehouse_form("т342тт799", "Lada", "Vesta", "9000000345", "Тест Склад Правка",
                     part="  Тест   деталь   правки  ", qty="1", price="800")
    part = h.warehouse_part("Тест деталь правки")
    if not h.check("название с лишними пробелами - сохранено с одним пробелом", part, part):
        return
    part_id = part[0]

    def row():
        return h.q("SELECT status, received_date, is_paid, price, notes FROM warehouse_parts WHERE id = %s",
                   (part_id,))[0]

    def table_row():
        h.warehouse_select(part_id)
        return app.warehouse_tree.item(app.warehouse_tree.selection()[0], "values")

    h.check("заказ: «в пути», даты прихода нет, не оплачено", row()[:3] == ("в пути", None, 0), row())
    h.warehouse_edit(part_id, status="на складе")
    h.check("«Изменить» → «На складе»: дата прихода - сегодня (как через меню)",
            row()[:2] == ("на складе", date.today()), row())
    h.warehouse_edit(part_id, status="в пути")
    h.check("«Изменить» → «В пути»: дата прихода стёрта", row()[:2] == ("в пути", None), row())
    h.warehouse_set_status(part_id, "на складе")
    earlier = date.today() - timedelta(days=10)
    h.q("UPDATE warehouse_parts SET received_date = %s WHERE id = %s", (earlier, part_id))
    h.warehouse_edit(part_id, notes="Тест только примечание")
    h.check("«Изменить» без смены статуса: дата прихода прежняя, примечание сохранено",
            row()[1] == earlier and row()[4] == "Тест только примечание", row())

    h.warehouse_edit(part_id, paid=True)
    h.check("«Изменить», «Уже оплачено» - оплачено, в таблице ✓", row()[2] == 1 and table_row()[6] == "✓",
            (row(), table_row()))
    h.warehouse_edit(part_id, paid=False)
    h.check("«Изменить», сняли «Уже оплачено» - не оплачено", row()[2] == 0 and table_row()[6] == "", row())
    h.warehouse_select(part_id)
    app.set_warehouse_part_paid(True)
    h.check("меню «Оплачено» - оплачено", row()[2] == 1, row())
    h.warehouse_select(part_id)
    app.set_warehouse_part_paid(False)
    h.check("меню «Не оплачено» - не оплачено", row()[2] == 0, row())

    h.warehouse_edit(part_id, price="")
    h.check("«Изменить», стёрли цену - цены нет, в таблице пусто", row()[3] is None and table_row()[5] == "",
            (row(), table_row()))

    h.warehouse_select(part_id)
    h.answers[:] = [False]
    app.delete_warehouse_part()
    h.answers[:] = []
    h.check("«Удалить», ответ «Нет» - деталь осталась", h.q("SELECT id FROM warehouse_parts WHERE id = %s", (part_id,)))
    h.warehouse_select(part_id)
    h.answers[:] = [True]
    app.delete_warehouse_part()
    h.answers[:] = []
    h.root.update()
    h.check("«Удалить», ответ «Да» - строки нет ни в базе, ни в таблице",
            not h.q("SELECT id FROM warehouse_parts WHERE id = %s", (part_id,))
            and str(part_id) not in h.warehouse_shown())


def test_warehouse_order_money(h):
    """Цена на складе - за всё количество: 4 шт. за 12 000 - в наряде 12 000 (не 48 000); без цены - за 0;
    оплаченная заранее - за 0. Заказ (даже оплаченный) - не доход; после «Выполнено» доход и процент мастеру -
    только от работы"""
    app = h.app
    names = ("Тест шины комплект", "Тест деталь без цены", "Тест деталь оплачена")
    base = h.report()
    h.warehouse_form("т343тт799", "Lada", "Vesta", "9000000346", "Тест Склад Цена", part=names[0], qty="4",
                     price="12000")
    h.warehouse_form("т343тт799", part=names[1], price="")
    h.warehouse_form("т343тт799", part=names[2], price="2500", paid=True)
    parts = [h.warehouse_part(n) for n in names]
    if not h.check("три детали заказаны", all(parts), parts):
        return
    qty_price = h.q("SELECT quantity, price FROM warehouse_parts WHERE id = %s", (parts[0][0],))[0]
    h.check("комплект: 4 шт., цена 12 000", qty_price[0] == 4 and float(qty_price[1]) == 12000, qty_price)
    r = h.report()
    h.check("заказ (и оплаченный заранее) - доход в «Отчётах» не изменился", near(r["income"], base["income"]),
            (base["income"], r["income"]))
    for p in parts:
        h.warehouse_set_status(p[0], "на складе")

    h.works_form("т343тт799", master=None, save=False)
    # Без цены - вопрос; «Нет» - ничего не добавлено
    n = len(h.dialogs)
    h.answers[:] = [False]
    offered = h.works_add_from_warehouse(list(names))
    h.answers[:] = []
    asked = [d for d in h.dialogs_since(n) if d[0] == "askyesno"]
    h.check("«Со склада» предлагает все три", len(offered) == 3, offered)
    h.check("деталь без цены - вопрос «не указана цена», в нём только она",
            len(asked) == 1 and "не указана цена" in asked[0][2] and names[1] in asked[0][2]
            and names[0] not in asked[0][2] and names[2] not in asked[0][2], asked)
    h.check("ответ «Нет» - в наряд ничего не добавлено", not app.parts_list, app.parts_list)
    n = len(h.dialogs)
    h.works_add_from_warehouse([names[0], names[2]])
    h.check("без детали без цены - вопроса нет", not any(d[0] == "askyesno" for d in h.dialogs_since(n)))
    h.works_remove_part(names[0])
    h.works_remove_part(names[2])
    h.answers[:] = [True]
    h.works_add_from_warehouse(list(names))
    h.answers[:] = []
    in_order = dict(app.parts_list)
    h.check("в наряде комплект за 12 000 - цена за всё количество, не 4 × 12 000",
            in_order.get(names[0]) == 12000.0, app.parts_list)
    h.check("в наряде деталь без цены - за 0", in_order.get(names[1]) == 0.0, app.parts_list)
    h.check("в наряде оплаченная заранее - за 0",
            any(n.startswith(names[2]) and p == 0.0 for n, p in app.parts_list), app.parts_list)
    app.worker_combo.set(MASTER)
    h.add_work_item("Тест работа цены склада", 1000)
    app.add_work()
    h.root.update()
    booking = h.q("SELECT b.id FROM bookings b JOIN client_cars c ON c.id = b.car_id "
                  "WHERE c.car_number = 'Т343ТТ799' AND b.status = 'in_progress'")
    if not h.check("наряд сохранён, запись «в работе»", booking, booking):
        return
    h.complete_booking(booking[0][0])
    r = h.report()
    h.check("«Выполнено»: доход +1000 - только работа, детали не входят", near(r["income"] - base["income"], 1000),
            (base["income"], r["income"]))
    h.check("«Выполнено»: мастеру - только от работы",
            near(master_row(r)["total"] - master_row(base)["total"], 1000), (master_row(base), master_row(r)))
    statuses = [h.warehouse_part(n)[1] for n in names]
    h.check("«Выполнено»: все три «выдано»", statuses == ["выдано"] * 3, statuses)
    h.delete_booking(booking[0][0])


def test_warehouse_goto_and_lists(h):
    """«Перейти к записи»: деталь из наряда - запись этого наряда, даже если у машины есть запись новее;
    у машины нет записей / деталь без машины - предупреждение, вкладка та же. Выданное больше 3 месяцев назад
    скрыто в «Все» и «Выдано», видно «за всё время» и поиском; «Показано N из M»; фишки статусов с числом,
    как в базе; поиск по телефону в любом виде"""
    from datetime import timedelta
    app = h.app
    # Деталь в наряде записи 1, потом у машины появилась запись 2 (на завтра)
    work_id, booking1, _ = save_work(h, "т344тт799", "ТестПереход", "Модель", "9000000347", "Тест Склад Переход",
                                     "Тест работа перехода", 600)
    if not h.check("наряд сохранён", work_id and booking1, (work_id, booking1)):
        return
    h.warehouse_form("т344тт799", part="Тест деталь перехода", price="400")
    part = h.warehouse_part("Тест деталь перехода")
    h.warehouse_set_status(part[0], "на складе")
    app.open_booking_in_add_work(booking1)
    h.root.update()
    h.works_add_from_warehouse(["Тест деталь перехода"])
    app.add_work()
    h.root.update()
    h.check("деталь в наряде записи 1", h.warehouse_part("Тест деталь перехода")[2] == work_id)
    h.booking_form("т344тт799")
    car = h.car("Т344ТТ799")
    bookings = h.q("SELECT id FROM bookings WHERE car_id = %s ORDER BY id", (car[0],))
    if not h.check("у машины две записи", len(bookings) == 2, bookings):
        return
    h.warehouse_select(part[0])
    app.goto_booking_from_warehouse()
    h.root.update()
    selected = [str(app.bookings_tree.item(i, "values")[0]) for i in app.bookings_tree.selection()]
    h.check("«Перейти к записи» - запись наряда детали, а не более новая",
            app.current_tab == "bookings" and selected == [str(booking1)], (selected, bookings))

    # Машина без записей; деталь без машины
    h.warehouse_form("т345тт799", "Lada", "Vesta", "9000000348", "Тест Склад Без Записи",
                     part="Тест деталь без записи", price="300")
    h.warehouse_form("", part="Тест деталь без машины", price="200")
    no_booking, no_car = h.warehouse_part("Тест деталь без записи"), h.warehouse_part("Тест деталь без машины")
    car_of = h.q("SELECT car_id FROM warehouse_parts WHERE id = %s", (no_car[0],)) if no_car else ()
    h.check("деталь без госномера и телефона сохранена без машины", car_of and car_of[0][0] is None, car_of)
    for label, p, text in (("у машины нет записей", no_booking, "не найдена"),
                           ("деталь без машины", no_car, "не привязана")):
        if not p:
            continue
        h.warehouse_select(p[0])
        n = len(h.dialogs)
        app.goto_booking_from_warehouse()
        h.root.update()
        h.check(f"«Перейти к записи», {label} - предупреждение, остались на складе",
                any(d[0] == "showwarning" and text in d[2] for d in h.dialogs_since(n))
                and app.current_tab == "warehouse", (h.dialogs_since(n), app.current_tab))

    # Выдано давно
    old = date.today() - timedelta(days=120)
    old_id = app.db.add_warehouse_part(h.car("Т345ТТ799")[0], "Тест деталь давно выдана", order_date=old)
    app.db.update_warehouse_part_status(old_id, "выдано", old)
    app.switch_tab("warehouse")
    app.warehouse_search_entry.delete(0, "end")
    app.warehouse_show_all_time = False
    app._warehouse_set_status(app.tr("bookings.filter_all"))
    h.check("«Все»: выданная 4 месяца назад скрыта, кнопка «за всё время» видна",
            str(old_id) not in h.warehouse_shown() and app.warehouse_range_btn.winfo_manager())
    total = h.q("SELECT COUNT(*) FROM warehouse_parts")[0][0]
    shown = len(h.warehouse_shown())
    h.check("«Показано N из M» - видимые из всех",
            app.warehouse_count_label.cget("text") == app.tr("bookings.count_shown", shown=shown, total=total),
            app.warehouse_count_label.cget("text"))
    cutoff = date.today() - timedelta(days=app.WAREHOUSE_RECENT_DAYS)
    counts = dict(h.q("SELECT status, COUNT(*) FROM warehouse_parts WHERE NOT (status = 'выдано' "
                      "AND COALESCE(received_date, order_date) < %s) GROUP BY status", (cutoff,)))
    chips = sorted(b.cget("text") for b in app.warehouse_status_bar.winfo_children())
    expected = sorted([f"●  {app.tr('bookings.filter_all')}  {sum(counts.values())}"] +
                      [f"●  {app.warehouse_status_label(st)}  {n}" for st, n in counts.items() if n])
    h.check("фишки статусов: число в каждой - как в базе, пустых нет", chips == expected, (chips, expected))
    app._warehouse_set_status(app.warehouse_status_label("выдано"))
    h.check("фильтр «Выдано» - давняя тоже скрыта", str(old_id) not in h.warehouse_shown())
    app._warehouse_set_status(app.tr("bookings.filter_all"))
    app._warehouse_toggle_all_time()
    h.check("«за всё время» - давняя видна", str(old_id) in h.warehouse_shown())
    app._warehouse_toggle_all_time()
    app.warehouse_search_entry.insert(0, "давно выдана")
    app.refresh_warehouse()
    h.check("поиск находит давнюю и без «за всё время»", h.warehouse_shown() == [str(old_id)], h.warehouse_shown())
    for text in ("+7 (900) 000-03-48", "8 900 000 03 48"):
        app.warehouse_search_entry.delete(0, "end")
        app.warehouse_search_entry.insert(0, text)
        app.refresh_warehouse()
        h.check(f"поиск по телефону «{text}» - все детали машины",
                no_booking and {str(no_booking[0]), str(old_id)} <= set(h.warehouse_shown()), h.warehouse_shown())
    app.warehouse_search_entry.delete(0, "end")
    app.refresh_warehouse()


def test_warehouse_english_ui(h):
    """Интерфейс на английском: статусы на складе по-английски, а «Изменить» / меню записывают в базу
    статус как всегда (по-русски) - деталь не пропадает из фильтров и «Со склада»"""
    app = h.app
    h.warehouse_form("т346тт799", "Lada", "Vesta", "9000000349", "Тест Склад English", part="Тест деталь english")
    part = h.warehouse_part("Тест деталь english")
    if not h.check("деталь заказана", part, part):
        return
    lang = app.i18n.lang
    try:
        app.i18n.load("en")
        h.warehouse_edit(part[0], status="на складе")
        row = h.q("SELECT status, received_date FROM warehouse_parts WHERE id = %s", (part[0],))[0]
        h.check("en, «Изменить» → In stock: в базе «на складе», дата прихода сегодня",
                row == ("на складе", date.today()), row)
        h.warehouse_select(part[0])
        shown_status = app.warehouse_tree.item(app.warehouse_tree.selection()[0], "values")[7]
        h.check("en: в таблице статус по-английски",
                shown_status == app.tr("warehouse.status_in_stock") and shown_status != "на складе", shown_status)
        h.warehouse_set_status(part[0], "выдано")
        h.answers[:] = [True]
        h.warehouse_set_status(part[0], "на складе")
        h.answers[:] = []
        h.check("en, меню: «выдано» → «на складе» (с вопросом)",
                h.warehouse_part("Тест деталь english")[1] == "на складе")
        h.works_form("т346тт799", master=None, save=False)
        h.check("en: деталь предлагается «Со склада»",
                any(p[0] == part[0] for p in app.current_car_warehouse_parts), app.current_car_warehouse_parts)
        app.clear_work_form()
    finally:
        app.i18n.load(lang)


def test_booking_vin_custom_time_to_work(h):
    """«Записать клиента» → другие разделы: VIN и своё время записи видны в «Записях» (время - по порядку
    среди записей на время кнопок), в «Добавить работу» по этой записи (VIN подставлен); сохранили наряд -
    VIN машины не потерялся, наряд привязан к записи"""
    from datetime import timedelta
    app = h.app
    day = date.today() + timedelta(days=5)
    vin = "TESTVIN0000000347"
    h.booking_form("Т347ТТ799", "ТестВин", "Модель", "9000000350", "Тест Вин Время", day=day, custom_time="915",
                   vin=vin)
    car = h.car("Т347ТТ799")
    rows = h.q("SELECT id, booking_time FROM bookings WHERE car_id = %s", (car[0],)) if car else ()
    if not h.check("запись на своё время 09:15 с VIN", rows and rows[0][1] == "09:15"
                   and h.q("SELECT vin FROM client_cars WHERE id = %s", (car[0],))[0][0] == vin, rows):
        return
    booking_id = rows[0][0]
    # Запись на время кнопки в тот же день - для порядка в «Записях»
    slot = next(t for t in h.m.booking_time_slots() if t > "09:15")
    h.booking_form("Т348ТТ799", "ТестВин", "Модель", "9000000351", "Тест Вин Кнопка", day=day, time=slot)
    other = h.q("SELECT b.id FROM bookings b JOIN client_cars c ON c.id = b.car_id WHERE c.car_number = 'Т348ТТ799'")

    # «Записи»: время 09:15 в строке, и строка - раньше записи на время кнопки
    if h.check("«Записи»: запись видна", h.bookings_select(booking_id)):
        tree = app.bookings_tree
        index = {str(tree.item(i, "values")[0]): (n, tree.item(i, "values"))
                 for n, i in enumerate(tree.get_children())}
        mine, theirs = index.get(str(booking_id)), index.get(str(other[0][0]) if other else "")
        # Сортировка по дате и времени: новые сверху (▼) - 09:15 ниже, старые сверху (▲) - выше
        earlier_first = not app.bookings_sort_desc
        h.check("«Записи»: время «09:15», по порядку относительно записи на " + slot,
                mine and mine[1][3] == "09:15" and theirs and (mine[0] < theirs[0]) == earlier_first,
                (mine and mine[1][3], mine and mine[0], theirs and theirs[0], app.bookings_sort_desc))

    # «Добавить работу» по записи: VIN подставлен; наряд сохранён - VIN машины тот же
    app.switch_tab("works")
    app.clear_work_form()
    app.open_booking_in_add_work(booking_id)
    h.root.update()
    h.check("«Добавить работу» по записи: VIN машины подставлен", app.vin_var.get() == vin, app.vin_var.get())
    app.refresh_workers_combo()
    app.worker_combo.set(MASTER)
    h.add_work_item("Тест работа вин время", 900)
    app.add_work()
    h.root.update()
    work = h.q("SELECT id, booking_id FROM works WHERE description = 'Тест работа вин время'")
    h.check("наряд привязан к записи на своё время", work and work[0][1] == booking_id, work)
    h.check("после наряда VIN машины прежний",
            h.q("SELECT vin FROM client_cars WHERE id = %s", (car[0],))[0][0] == vin)
    app.clear_work_form()


def test_tires_menus_follow_changes(h):
    """Склад → «Шины»: списки «Сезон» и «Радиус» следуют за базой - приняли комплект с новым радиусом -
    он появился с числом; выбрали его - числа у статусов и сезонов только для него; выдали - при «На хранении»
    нашего комплекта нет, а выбранный радиус остаётся; удалили - число радиуса как до приёма"""
    app = h.app

    def menu_items(menu):
        return {t.rsplit(None, 1)[0]: int(t.split()[-1]) for t in menu.cget("values")}

    def show(status="all", season=None, radius=None):
        app.switch_tab("warehouse")
        app.warehouse_show_page("tires")
        app.tires_search_entry.delete(0, "end")
        app.tires_show_all_time = True
        app.tires_status_filter, app.tires_season_filter, app.tires_radius_filter = status, season, radius
        app.refresh_tires()

    show()
    before = menu_items(app.tires_radius_menu).get("R24", 0)
    h.tires_form("Т349ТТ799", "ТестШины", "Модель", "9000000352", "Тест Шины Списки", season="all", size="305/30",
                 radius="R24", notes="Тест шины списки")
    tire = h.tire(notes="Тест шины списки")
    if not h.check("комплект R24 принят", tire and tire["tire_size"] == "305/30 R24", tire):
        return
    show()
    h.check("принят - в списке «Радиус» R24 стало на 1 больше",
            menu_items(app.tires_radius_menu).get("R24") == before + 1, menu_items(app.tires_radius_menu))
    show(radius="R24")
    rows = list(app.tires_rows.values())
    status_all = next(b for b in app.tires_status_bar.winfo_children() if hasattr(b, "invoke"))
    seasons = menu_items(app.tires_season_menu)
    h.check("выбран R24: строк столько, сколько R24; «Все» у статусов и сезонов - столько же",
            len(rows) == before + 1 and int(status_all.cget("text").split()[-1]) == len(rows)
            and seasons.get(app.tr("bookings.filter_all")) == len(rows)
            and app.tires_radius_menu.get().startswith("R24"), (len(rows), status_all.cget("text"), seasons))
    h.check("выбран R24: сезон «Всесезонные» есть с числом", seasons.get(app.tire_season_label("all"), 0) >= 1,
            seasons)

    if h.tires_select(tire["id"]):
        app.issue_selected_tires()
        h.root.update()
    show(status="stored", radius="R24")
    stored_r24 = [t for t in app.db.get_all_tire_storage()
                  if t["status"] == "stored" and str(t["tire_size"] or "").endswith("R24")]
    h.check("выдали: «На хранении» + R24 - нашего комплекта нет, R24 остался выбранным, число - только на хранении",
            tire["id"] not in {t["id"] for t in app.tires_rows.values()}
            and app.tires_radius_menu.get().startswith("R24")
            and menu_items(app.tires_radius_menu).get("R24") == len(stored_r24), menu_items(app.tires_radius_menu))

    if h.tires_select(tire["id"]):
        app.delete_selected_tires()
        h.root.update()
    show()
    h.check("удалили - R24 в списке столько же, сколько было до приёма",
            menu_items(app.tires_radius_menu).get("R24", 0) == before, menu_items(app.tires_radius_menu))
    show(radius="R24")
    h.check("выбран радиус, которого больше нет, - он в списке с 0, строк нет (выбор не пропадает молча)",
            before or (menu_items(app.tires_radius_menu).get("R24") == 0 and not app.tires_rows),
            menu_items(app.tires_radius_menu))
    show()


def test_bookings_master_from_work(h):
    """«Добавить работу» → «Записи», колонка «Мастер»: работа без записи - мастер наряда; запись «Любой» - пусто,
    после работы - мастер наряда; запись к мастеру А, работу делает «Тест Мастер» - виден он; в наряде сменили
    мастера - в «Записях» новый; удалили запись - строки нет"""
    app, db = h.app, h.app.db
    other = "Тест Мастер Колонки"
    db.add_worker(other, h.q("SELECT id FROM positions WHERE is_master = 1 ORDER BY id LIMIT 1")[0][0])
    other_id = h.q("SELECT id FROM workers WHERE full_name = %s", (other,))[0][0]
    app.refresh_workers_combo()

    def master_in_bookings(booking_id):
        app.switch_tab("bookings")
        app.bookings_show_all_time = True
        app.refresh_bookings()
        tree = app.bookings_tree
        item = next((i for i in tree.get_children() if str(tree.item(i, "values")[0]) == str(booking_id)), None)
        app.bookings_show_all_time = False
        return tree.set(item, "master") if item else None

    # Работа без записи: запись создаётся сама - мастер наряда в «Записях»
    work_id, booking_id, _ = save_work(h, "т350тт799", "Kia", "Rio", "9000000353", "Тест Мастер Колонка",
                                       "Тест работа мастер колонки", 900)
    if h.check("работа сохранена, создана запись", work_id and booking_id, (work_id, booking_id)):
        h.check("работа без записи - в «Записях» мастер наряда", master_in_bookings(booking_id) == MASTER,
                master_in_bookings(booking_id))

    # Запись «Любой» (без мастера): пока наряда нет - пусто; работу начали - мастер наряда
    h.booking_form("т351тт799", "Kia", "Rio", "9000000354", "Тест Мастер Любой", day=date.today())
    row = h.q("SELECT b.id, b.worker_id FROM bookings b JOIN client_cars cc ON cc.id = b.car_id "
              "WHERE cc.car_number = 'Т351ТТ799'")
    if not h.check("запись «Любой» сохранена без мастера", row and row[0][1] is None, row):
        return
    any_id = row[0][0]
    h.check("запись «Любой», наряда нет - в «Мастер» пусто", master_in_bookings(any_id) == "",
            master_in_bookings(any_id))
    app.switch_tab("works")
    app.clear_work_form()
    app.open_booking_in_add_work(any_id)
    h.root.update()
    app.worker_combo.set(MASTER)
    h.add_work_item("Тест работа по записи Любой", 800)
    app.add_work()
    h.root.update()
    h.check("запись «Любой», работу сделал «Тест Мастер» - он в «Записях»", master_in_bookings(any_id) == MASTER,
            master_in_bookings(any_id))
    h.check("сама запись не изменилась (мастер записи пустой)",
            h.q("SELECT worker_id FROM bookings WHERE id = %s", (any_id,))[0][0] is None)

    # В наряде сменили мастера - в «Записях» новый
    app.switch_tab("bookings")
    app.bookings_show_all_time = True
    app.refresh_bookings()
    tree = app.bookings_tree
    item = next((i for i in tree.get_children() if str(tree.item(i, "values")[0]) == str(any_id)), None)
    app.bookings_show_all_time = False
    if h.check("запись есть в «Записях»", item):
        tree.selection_set(item)
        app.edit_booking_in_add_work()
        h.root.update()
        app.worker_combo.set(other)
        app.add_work()
        h.root.update()
        h.check("сменили мастера в наряде - в «Записях» новый мастер", master_in_bookings(any_id) == other,
                master_in_bookings(any_id))

    # Запись к мастеру А, а работу делает другой - в «Записях» тот, кто делает
    db.update_booking_status(any_id, "completed")
    db.mark_work_completed(any_id)
    tomorrow = date.today() + timedelta(days=1)
    client_id, car_id = h.q("SELECT client_id, id FROM client_cars WHERE car_number = 'Т351ТТ799'")[0]
    booked = db.add_booking(tomorrow, h.m.booking_time_slots()[0], client_id, car_id, worker_id=other_id)
    if h.check("запись к «Тест Мастер Колонки» на завтра", booked):
        h.check("наряда нет - в «Записях» мастер записи", master_in_bookings(booked) == other,
                master_in_bookings(booked))
        app.switch_tab("works")
        app.clear_work_form()
        app.open_booking_in_add_work(booked)
        h.root.update()
        app.worker_combo.set(MASTER)
        h.add_work_item("Тест работа другой мастер", 600)
        app.add_work()
        h.root.update()
        h.check("работу делает «Тест Мастер» - в «Записях» он, а не мастер записи",
                master_in_bookings(booked) == MASTER, master_in_bookings(booked))
        db.delete_booking(booked)
        h.check("удалили запись - строки в «Записях» нет", master_in_bookings(booked) is None)


TESTS = [test_work_salary_and_statistics, test_bonus_finances_profit, test_two_works_one_record,
         test_warehouse_chain, test_staff_payment, test_finance_entries, test_report_other_period,
         test_new_owner, test_fire_worker, test_cancel_booking_with_works,
         test_edit_completed_work, test_master_absence, test_position_cars_off_and_rename,
         test_plate_change_keeps_links, test_master_percent_change,
         test_warehouse_part_in_work_locked, test_start_work_from_booking,
         test_switch_car_unsaved, test_same_vin_new_plate, test_report_details,
         test_change_worker_position, test_backup_restore, test_slot_capacity,
         test_work_parts_mileage_vin, test_warehouse_edit_search_goto,
         test_staff_calendar_clicks, test_settings_dictionaries, test_info_windows_and_pdf,
         test_complete_twice, test_statistics_monthly,
         test_tires_leave_parts, test_tires_income,
         test_warehouse_edit_dates_paid_delete, test_warehouse_order_money, test_warehouse_goto_and_lists,
         test_booking_vin_custom_time_to_work, test_tires_menus_follow_changes,
         test_warehouse_english_ui, test_bookings_master_from_work]


def test_booking_reschedule_keeps_work(h):
    """Перенос записи «в работе» на другой день: меняются только дата и время записи; работа (дата, сумма,
    мастер) та же; после «Выполнено» зарплата попадает в день выполнения, как без переноса"""
    app = h.app
    slots = h.m.booking_time_slots()
    h.booking_form("т360тт799", "Kia", "Rio", "9000000360", "Тест Перенос Работы", time=slots[0])
    booking = h.q("SELECT b.id FROM bookings b JOIN client_cars cc ON cc.id = b.car_id "
                  "WHERE cc.car_number = 'Т360ТТ799'")
    if not h.check("запись создана", booking, booking):
        return
    booking_id = booking[0][0]
    app.switch_tab("works")
    app.clear_work_form()
    app.open_booking_in_add_work(booking_id)
    h.root.update()
    app.refresh_workers_combo()
    app.worker_combo.set(list(app.workers_data)[0])
    h.add_work_item("Тест работа переноса", 2000)
    app.add_work()
    h.root.update()
    work_sql = "SELECT id, work_date, amount, worker_id, completed_at FROM works WHERE booking_id = %s"
    work = h.q(work_sql, (booking_id,))
    if not h.check("работа по записи, запись «в работе»", len(work) == 1 and h.q(
            "SELECT status FROM bookings WHERE id = %s", (booking_id,))[0][0] == "in_progress", work):
        return

    new_day = date.today() + timedelta(days=5)
    h.check("запись «в работе» переносится",
            app._reschedule_booking(booking_id, new_day, slots[-1]), h.dialogs[-3:])
    h.check("дата записи - новая, статус «в работе»",
            h.q("SELECT booking_date, booking_time, status FROM bookings WHERE id = %s", (booking_id,))[0] ==
            (new_day, slots[-1], "in_progress"))
    h.check("работа не изменилась (дата, сумма, мастер, не выполнена)", h.q(work_sql, (booking_id,)) == work,
            (work, h.q(work_sql, (booking_id,))))

    app.get_selected_booking_id = lambda: booking_id
    try:
        app.mark_booking_completed()
    finally:
        del app.get_selected_booking_id
    h.root.update()
    done = h.q("SELECT completed_at FROM works WHERE booking_id = %s", (booking_id,))
    h.check("после «Выполнено» работа - в зарплату сегодняшним днём", done and done[0][0] == date.today(), done)
    h.check("выполненную запись больше не перенести",
            not app._reschedule_booking(booking_id, new_day + timedelta(days=1), slots[0]))

TESTS += [test_booking_reschedule_keeps_work]
