"""
Диагностический тест для проблемы слияния групп 4 и 6
"""
import pytest
from services.scatter.scatter import Scatter
from domain.models.point import Point
from domain.types.direction import Direction


def test_group_merge_issue_diagnosis():
    """
    Тест для диагностики проблемы слияния удаленных групп.
    Проверяем, почему группы 4 и 6 могут сливаться, когда они далеко друг от друга.
    """
    # ARRANGE - создаем сценарий с удаленными группами
    scatter = Scatter(
        min_group_size=3,
        scan_radius=0.2,  # Небольшой радиус сканирования
        sector_size=6.0,
    )
    
    # Группа 4: точки в левой части плоскости
    group_4_points = [
        Point(x=-0.8, y=0.0, direction=Direction.UP, id=0, group_id=4),
        Point(x=-0.75, y=0.05, direction=Direction.UP, id=1, group_id=4),
        Point(x=-0.85, y=-0.05, direction=Direction.UP, id=2, group_id=4),
    ]
    
    # Группа 6: точки в правой части плоскости (далеко от группы 4)
    group_6_points = [
        Point(x=0.8, y=0.0, direction=Direction.UP, id=3, group_id=6),
        Point(x=0.75, y=0.05, direction=Direction.UP, id=4, group_id=6),
        Point(x=0.85, y=-0.05, direction=Direction.UP, id=5, group_id=6),
    ]
    
    # Промежуточная точка, которая может стать "мостом" между группами
    bridge_point = Point(x=0.0, y=0.0, direction=Direction.UP, id=6, group_id=-1)
    
    # Добавляем все точки
    all_points = group_4_points + group_6_points + [bridge_point]
    
    for point in all_points:
        scatter.points.append(point)
    
    # Создаем группы вручную
    from domain.models.group import Group
    
    group_4 = Group(id=4, direction=Direction.UP, min_size=3)
    group_6 = Group(id=6, direction=Direction.UP, min_size=3)
    
    for point in group_4_points:
        group_4.add_point(point)
    for point in group_6_points:
        group_6.add_point(point)
    
    # Заполняем список групп 
    scatter.groups = [group_4, group_6]  # Группы с id 4 и 6 становятся индексами 0 и 1
    # Но сохраняем оригинальные ID в объектах групп
    scatter.next_group_id = 7
    
    # Подготавливаем сканирование соседей
    scatter.prepare_neighbor_scanning()
    scatter.scan_all_points()
    
    print(f"Расстояние между группами 4 и 6:")
    for p4 in group_4_points:
        for p6 in group_6_points:
            dist = p4.distance(p6)
            print(f"  Точка {p4.id} -> Точка {p6.id}: {dist:.3f}")
    
    print(f"Scan radius: {scatter.scan_radius}")
    print(f"Соседи промежуточной точки {bridge_point.id}: {[n.id for n in bridge_point.neighbors.values()]}")
    
    # ACT - пытаемся перегруппировать промежуточную точку
    initial_group_4_size = len(scatter.groups[0].points)  # group_4 теперь по индексу 0
    initial_group_6_size = len(scatter.groups[1].points)  # group_6 теперь по индексу 1
    
    print(f"До перегруппировки:")
    print(f"  Группа 4 (индекс 0): {initial_group_4_size} точек")
    print(f"  Группа 6 (индекс 1): {initial_group_6_size} точек")
    print(f"  Промежуточная точка group_id: {bridge_point.group_id}")
    
    # Визуализируем до
    scatter.visualize("/home/v-novikov/go/src/github.com/trading-bot/main/trading-bot/ml-agent/data/scatter/test/group_merge_diagnosis/before.png", debug=True)
    
    scatter.regroup(bridge_point)
    
    # ASSERT - проверяем результат
    print(f"После перегруппировки:")
    print(f"  Группа 4 (индекс 0): {len(scatter.groups[0].points) if len(scatter.groups) > 0 else 0} точек")
    print(f"  Группа 6 (индекс 1): {len(scatter.groups[1].points) if len(scatter.groups) > 1 else 0} точек")
    print(f"  Промежуточная точка group_id: {bridge_point.group_id}")
    print(f"  Всего групп: {len(scatter.groups)}")
    
    # Визуализируем после
    scatter.visualize("/home/v-novikov/go/src/github.com/trading-bot/main/trading-bot/ml-agent/data/scatter/test/group_merge_diagnosis/after.png", debug=True)
    
    # Проверяем, что удаленные группы НЕ должны сливаться
    # Анализируем все группы и их содержимое
    print(f"Анализ групп после перегруппировки:")
    for i, group in enumerate(scatter.groups):
        if group:
            point_ids = [p.id for p in group.points]
            print(f"  Группа {i} (id={group.id}): точки {point_ids}")
    
    # Проверяем группировку по точкам
    original_group_4_ids = {0, 1, 2}
    original_group_6_ids = {3, 4, 5}
    
    # Находим, где сейчас находятся точки из оригинальных групп
    group_4_points_now = set()
    group_6_points_now = set()
    
    for point in scatter.points:
        if point.id in original_group_4_ids:
            group_4_points_now.add(point.group_id)
        elif point.id in original_group_6_ids:
            group_6_points_now.add(point.group_id)
    
    print(f"Точки из оригинальной группы 4 теперь в группах: {group_4_points_now}")
    print(f"Точки из оригинальной группы 6 теперь в группах: {group_6_points_now}")
    
    # Проверяем, что точки из разных групп не смешались
    if len(group_4_points_now) == 1 and len(group_6_points_now) == 1:
        group_4_new_id = list(group_4_points_now)[0]
        group_6_new_id = list(group_6_points_now)[0]
        
        # Группы НЕ должны слиться в одну
        assert group_4_new_id != group_6_new_id, f"ПРОБЛЕМА: Удаленные группы 4 и 6 слились в группу {group_4_new_id}!"
        
        print("✅ Тест пройден: удаленные группы остались раздельными")
    else:
        print(f"⚠️ Неожиданное поведение: группы разделились или объединились нестандартным образом")


def test_groups_of_neighbors_validation():
    """
    Тест для проверки метода groups_of_neighbors - не возвращает ли он некорректные group_id
    """
    scatter = Scatter(min_group_size=3, scan_radius=0.5)
    
    # Создаем точку с соседями из разных групп
    center_point = Point(x=0.0, y=0.0, direction=Direction.UP, id=0, group_id=-1)
    neighbor_1 = Point(x=0.2, y=0.0, direction=Direction.UP, id=1, group_id=2)  # Группа 2
    neighbor_2 = Point(x=-0.2, y=0.0, direction=Direction.UP, id=2, group_id=5)  # Группа 5
    
    # Добавляем соседей в центральную точку
    center_point.neighbors[0] = neighbor_1
    center_point.neighbors[180] = neighbor_2
    
    # Создаем только группу 2 (группы 5 не существует)
    from domain.models.group import Group
    scatter.groups = [None, None, Group(id=2, direction=Direction.UP), None, None, None]
    
    # Проверяем, что метод правильно фильтрует несуществующие группы
    neighbor_groups = scatter.groups_of_neighbors(center_point)
    
    print(f"Группы соседей: {neighbor_groups}")
    print(f"Длина списка групп: {len(scatter.groups)}")
    
    # Должна вернуться только группа 2, так как группы 5 не существует
    assert 2 in neighbor_groups, "Группа 2 должна быть в списке"
    assert 5 not in neighbor_groups, "Группа 5 не должна быть в списке (не существует)"


def test_add_to_group_validation():
    """
    Тест для проверки валидации в методе add_to_group
    """
    scatter = Scatter(min_group_size=3, scan_radius=0.5)
    
    # Создаем группы
    from domain.models.group import Group
    group_1 = Group(id=1, direction=Direction.UP, min_size=3)
    group_2 = Group(id=2, direction=Direction.DOWN, min_size=3)
    
    scatter.groups = [None, group_1, group_2]
    
    # Пытаемся добавить UP точку в DOWN группу
    up_point = Point(x=0.0, y=0.0, direction=Direction.UP, id=0, group_id=-1)
    
    print(f"До добавления: точка group_id = {up_point.group_id}")
    
    # Это должно быть заблокировано из-за несовместимости направлений
    scatter.add_to_group(up_point, 2)  # Пытаемся добавить в DOWN группу
    
    print(f"После добавления: точка group_id = {up_point.group_id}")
    print(f"Точка в группе 2: {up_point in group_2.points}")
    
    # Точка НЕ должна быть добавлена в группу с несовместимым направлением
    assert up_point.group_id == -1, "Точка не должна быть добавлена в группу с несовместимым направлением"
    assert up_point not in group_2.points, "Точка не должна быть в списке точек группы 2"


if __name__ == "__main__":
    test_group_merge_issue_diagnosis()
    test_groups_of_neighbors_validation()  
    test_add_to_group_validation()
