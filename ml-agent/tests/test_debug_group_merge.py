"""
Тест с детальной отладочной информацией для выявления причины слияния групп
"""
import pytest
from services.scatter.scatter import Scatter
from domain.models.point import Point
from domain.types.direction import Direction
from domain.models.group import Group


def test_debug_group_merge_real_scenario():
    """
    Тест с максимальной отладочной информацией для понимания причины слияния групп
    """
    print("=" * 80)
    print("🔍 ОТЛАДКА СЛИЯНИЯ ГРУПП - РЕАЛЬНЫЙ СЦЕНАРИЙ")
    print("=" * 80)
    
    # Создаем scatter с теми же параметрами, что могли быть в реальной системе
    scatter = Scatter(
        min_group_size=3,
        scan_radius=0.5,  # Средний начальный радиус
        sector_size=6.0,
    )
    
    print(f"Начальные параметры:")
    print(f"  scan_radius: {scatter.scan_radius}")
    print(f"  min_group_size: {scatter.min_group_size}")
    print(f"  sector_size: {scatter.sector_size}")
    
    # Сценарий 1: Добавляем точки через add_point (нормальный путь)
    print(f"\n📍 Добавляем точки через add_point()...")
    
    # Группа 1: левая сторона
    left_points = [
        Point(x=-0.8, y=0.1, direction=Direction.UP),
        Point(x=-0.75, y=0.05, direction=Direction.UP),
        Point(x=-0.85, y=0.15, direction=Direction.UP),
    ]
    
    # Группа 2: правая сторона
    right_points = [
        Point(x=0.8, y=0.1, direction=Direction.UP),
        Point(x=0.75, y=0.05, direction=Direction.UP),
        Point(x=0.85, y=0.15, direction=Direction.UP),
    ]
    
    all_initial_points = left_points + right_points
    
    for i, point in enumerate(all_initial_points):
        print(f"\nДобавляем точку {i}: ({point.x:.3f}, {point.y:.3f})")
        scatter.add_point(point)
    
    # Группируем точки
    print(f"\n🔄 Группируем точки...")
    scatter.scan_all_points()
    scatter.group()
    
    print(f"\nСостояние после группировки:")
    for i, group in enumerate(scatter.groups):
        if group:
            point_coords = [(p.x, p.y) for p in group.points]
            print(f"  Группа {i} (id={group.id}): {len(group.points)} точек {point_coords}")
    
    # Проверяем расстояния между группами
    if len(scatter.groups) >= 2:
        group1_points = scatter.groups[0].points
        group2_points = scatter.groups[1].points
        
        min_distance = float('inf')
        max_distance = 0
        for p1 in group1_points:
            for p2 in group2_points:
                dist = p1.distance(p2)
                min_distance = min(min_distance, dist)
                max_distance = max(max_distance, dist)
        
        print(f"\n📏 Расстояния между группами:")
        print(f"  Минимальное: {min_distance:.3f}")
        print(f"  Максимальное: {max_distance:.3f}")
        print(f"  Текущий scan_radius: {scatter.scan_radius:.3f}")
        print(f"  Радиус покрывает расстояние: {'ДА' if scatter.scan_radius >= min_distance else 'НЕТ'}")
    
    # Теперь добавляем промежуточную точку, которая может вызвать слияние
    print(f"\n🎯 Добавляем потенциально проблемную точку...")
    
    bridge_point = Point(x=0.0, y=0.1, direction=Direction.UP)  # Между группами
    scatter.add_point(bridge_point)
    
    print(f"\n🔄 Вызываем regroup для промежуточной точки...")
    scatter.regroup(bridge_point)
    
    print(f"\n📊 ФИНАЛЬНОЕ СОСТОЯНИЕ:")
    for i, group in enumerate(scatter.groups):
        if group:
            point_coords = [(p.x, p.y, p.id) for p in group.points]
            print(f"  Группа {i} (id={group.id}): {len(group.points)} точек")
            for x, y, pid in point_coords:
                print(f"    Точка {pid}: ({x:.3f}, {y:.3f})")
    
    # Анализируем результат
    original_left_ids = {0, 1, 2}
    original_right_ids = {3, 4, 5}
    bridge_id = {6}
    
    # Находим, где сейчас находятся точки
    left_groups = set()
    right_groups = set()
    bridge_groups = set()
    
    for point in scatter.points:
        if point.id in original_left_ids:
            left_groups.add(point.group_id)
        elif point.id in original_right_ids:
            right_groups.add(point.group_id)
        elif point.id in bridge_id:
            bridge_groups.add(point.group_id)
    
    print(f"\n🔍 АНАЛИЗ РЕЗУЛЬТАТА:")
    print(f"  Левые точки (0,1,2) в группах: {left_groups}")
    print(f"  Правые точки (3,4,5) в группах: {right_groups}")
    print(f"  Промежуточная точка (6) в группах: {bridge_groups}")
    
    # Проверяем слияние
    merged_groups = left_groups & right_groups
    if merged_groups:
        print(f"  🚨 СЛИЯНИЕ ОБНАРУЖЕНО! Группы слились в: {merged_groups}")
        return True
    else:
        print(f"  ✅ Группы остались раздельными")
        return False


def test_debug_specific_distance_scenario():
    """
    Тест с конкретными расстояниями для понимания пороговых значений
    """
    print("\n" + "=" * 80)
    print("🔍 ОТЛАДКА КОНКРЕТНЫХ РАССТОЯНИЙ")
    print("=" * 80)
    
    scatter = Scatter(min_group_size=3, scan_radius=0.3, sector_size=6.0)
    
    # Создаем группы с точно известными расстояниями
    print(f"Создаем группы с известными расстояниями...")
    
    # Группа A: плотный кластер слева
    group_a_points = [
        Point(x=-1.0, y=0.0, direction=Direction.UP, id=0),
        Point(x=-0.95, y=0.05, direction=Direction.UP, id=1), 
        Point(x=-1.05, y=-0.05, direction=Direction.UP, id=2),
    ]
    
    # Группа B: плотный кластер справа  
    group_b_points = [
        Point(x=1.0, y=0.0, direction=Direction.UP, id=3),
        Point(x=0.95, y=0.05, direction=Direction.UP, id=4),
        Point(x=1.05, y=-0.05, direction=Direction.UP, id=5),
    ]
    
    # Добавляем точки напрямую (имитируем загрузку данных)
    scatter.points = group_a_points + group_b_points
    
    # Создаем группы вручную
    group_a = Group(id=4, direction=Direction.UP, min_size=3)
    group_b = Group(id=6, direction=Direction.UP, min_size=3)
    
    for point in group_a_points:
        point.group_id = 4
        group_a.add_point(point)
    
    for point in group_b_points:
        point.group_id = 6
        group_b.add_point(point)
    
    # Создаем список групп с пропусками (как в реальной системе)
    scatter.groups = [None] * 7
    scatter.groups[4] = group_a
    scatter.groups[6] = group_b
    scatter.next_group_id = 7
    
    print(f"Исходное состояние:")
    print(f"  Группа 4: точки {[p.id for p in group_a.points]}")
    print(f"  Группа 6: точки {[p.id for p in group_b.points]}")
    
    # Вычисляем точные расстояния
    min_distance = float('inf')
    for p1 in group_a_points:
        for p2 in group_b_points:
            dist = p1.distance(p2)
            min_distance = min(min_distance, dist)
    
    print(f"  Минимальное расстояние между группами: {min_distance:.3f}")
    print(f"  Начальный scan_radius: {scatter.scan_radius:.3f}")
    
    # Вызываем prepare_neighbor_scanning (проблемный метод)
    print(f"\n🔧 Вызываем prepare_neighbor_scanning()...")
    scatter.prepare_neighbor_scanning()
    
    print(f"  scan_radius после prepare_neighbor_scanning: {scatter.scan_radius:.3f}")
    
    # Сканируем соседей
    scatter.scan_all_points()
    
    # Добавляем промежуточную точку
    bridge = Point(x=0.0, y=0.0, direction=Direction.UP, id=6)
    scatter.points.append(bridge)
    
    print(f"\n🎯 Добавляем промежуточную точку и вызываем regroup...")
    scatter.regroup(bridge)
    
    return True


if __name__ == "__main__":
    print("Запуск отладочных тестов...")
    
    print("\n" + "🔍 Тест 1: Реальный сценарий")
    result1 = test_debug_group_merge_real_scenario()
    
    print("\n" + "🔍 Тест 2: Конкретные расстояния")  
    result2 = test_debug_specific_distance_scenario()
    
    print(f"\n{'='*80}")
    print(f"ИТОГИ ОТЛАДКИ:")
    print(f"  Тест 1 (реальный сценарий): {'СЛИЯНИЕ' if result1 else 'НЕТ СЛИЯНИЯ'}")
    print(f"  Тест 2 (конкретные расстояния): выполнен")
    print(f"{'='*80}")
