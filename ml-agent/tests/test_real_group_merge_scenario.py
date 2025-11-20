"""
Тест реального сценария слияния групп 4 и 6 с правильной логикой радиуса
"""
import pytest
from services.scatter.scatter import Scatter
from domain.models.point import Point
from domain.types.direction import Direction


def test_real_group_merge_scenario():
    """
    Тест реального сценария: добавляем точки через add_point() 
    чтобы соблюсти правильную логику пересчета scan_radius
    """
    # ARRANGE
    scatter = Scatter(
        min_group_size=3,
        scan_radius=0.2,  # Начальный радиус
        sector_size=6.0,
    )
    
    print(f"Начальный scan_radius: {scatter.scan_radius}")
    print(f"points_since_last_full_recalc: {scatter.points_since_last_full_recalc}")
    
    # Добавляем точки группы 4 (левая сторона)
    group_4_points = [
        Point(x=-0.8, y=0.0, direction=Direction.UP),
        Point(x=-0.75, y=0.05, direction=Direction.UP),
        Point(x=-0.85, y=-0.05, direction=Direction.UP),
    ]
    
    for point in group_4_points:
        scatter.add_point(point)
        print(f"После добавления точки {point.id}: scan_radius = {scatter.scan_radius:.4f}, points_since_last_full_recalc = {scatter.points_since_last_full_recalc}")
    
    # Добавляем точки группы 6 (правая сторона)  
    group_6_points = [
        Point(x=0.8, y=0.0, direction=Direction.UP),
        Point(x=0.75, y=0.05, direction=Direction.UP),
        Point(x=0.85, y=-0.05, direction=Direction.UP),
    ]
    
    for point in group_6_points:
        scatter.add_point(point)
        print(f"После добавления точки {point.id}: scan_radius = {scatter.scan_radius:.4f}, points_since_last_full_recalc = {scatter.points_since_last_full_recalc}")
    
    # Сканируем соседей для всех точек
    scatter.scan_all_points()
    
    # Группируем точки
    scatter.group()
    
    print(f"После группировки:")
    print(f"  Всего групп: {len(scatter.groups)}")
    for i, group in enumerate(scatter.groups):
        if group:
            point_ids = [p.id for p in group.points]
            print(f"  Группа {i} (id={group.id}): точки {point_ids}")
    
    # Проверяем расстояния между группами
    left_points = scatter.points[:3]  # Первые 3 точки (группа 4)
    right_points = scatter.points[3:6]  # Следующие 3 точки (группа 6)
    
    min_distance = float('inf')
    for p1 in left_points:
        for p2 in right_points:
            dist = p1.distance(p2)
            min_distance = min(min_distance, dist)
    
    print(f"Минимальное расстояние между группами: {min_distance:.3f}")
    print(f"Финальный scan_radius: {scatter.scan_radius:.3f}")
    
    # Визуализируем результат
    scatter.visualize("/home/v-novikov/go/src/github.com/trading-bot/main/trading-bot/ml-agent/data/scatter/test/real_scenario/result.png", debug=True)
    
    # ASSERT - проверяем, что удаленные группы не слились
    left_group_ids = set(p.group_id for p in left_points if p.group_id >= 0)
    right_group_ids = set(p.group_id for p in right_points if p.group_id >= 0)
    
    print(f"Левые точки в группах: {left_group_ids}")
    print(f"Правые точки в группах: {right_group_ids}")
    
    # Если группы слились, это проблема
    merged_groups = left_group_ids & right_group_ids
    if merged_groups:
        print(f"🚨 ПРОБЛЕМА: Удаленные группы слились в группы {merged_groups}!")
        assert False, f"Удаленные группы не должны сливаться! Слились в группы: {merged_groups}"
    else:
        print("✅ Удаленные группы остались раздельными")
    
    # Теперь добавим промежуточную точку и посмотрим, что произойдет
    print(f"\n=== Добавляем промежуточную точку ===")
    bridge_point = Point(x=0.0, y=0.0, direction=Direction.UP)
    scatter.add_point(bridge_point)
    
    print(f"После добавления промежуточной точки:")
    print(f"  scan_radius = {scatter.scan_radius:.4f}")
    print(f"  points_since_last_full_recalc = {scatter.points_since_last_full_recalc}")
    
    # Перегруппировываем с новой точкой
    scatter.regroup(bridge_point)
    
    print(f"После перегруппировки:")
    print(f"  Всего групп: {len(scatter.groups)}")
    for i, group in enumerate(scatter.groups):
        if group:
            point_ids = [p.id for p in group.points]
            print(f"  Группа {i} (id={group.id}): точки {point_ids}")
    
    # Проверяем финальный результат
    left_group_ids_final = set(p.group_id for p in left_points if p.group_id >= 0)
    right_group_ids_final = set(p.group_id for p in right_points if p.group_id >= 0)
    
    print(f"Левые точки в группах (финал): {left_group_ids_final}")
    print(f"Правые точки в группах (финал): {right_group_ids_final}")
    print(f"Промежуточная точка в группе: {bridge_point.group_id}")
    
    # Финальная проверка
    merged_groups_final = left_group_ids_final & right_group_ids_final
    if merged_groups_final:
        print(f"🚨 КРИТИЧЕСКАЯ ПРОБЛЕМА: После добавления промежуточной точки удаленные группы слились в группы {merged_groups_final}!")
        
        # Визуализируем проблему
        scatter.visualize("/home/v-novikov/go/src/github.com/trading-bot/main/trading-bot/ml-agent/data/scatter/test/real_scenario/problem.png", debug=True)
        
        # Анализируем причину
        print(f"Соседи промежуточной точки: {[n.id for n in bridge_point.neighbors.values()]}")
        neighbor_groups = scatter.groups_of_neighbors(bridge_point)
        print(f"Группы соседей промежуточной точки: {neighbor_groups}")
        
        assert False, f"НАЙДЕНА ПРОБЛЕМА: Удаленные группы слились через промежуточную точку в группы: {merged_groups_final}"
    else:
        print("✅ Даже после добавления промежуточной точки удаленные группы остались раздельными")


def test_scan_radius_behavior_with_few_points():
    """
    Тест проверяет, как ведет себя scan_radius при добавлении небольшого количества точек
    """
    scatter = Scatter(scan_radius=0.1)
    
    initial_radius = scatter.scan_radius
    print(f"Начальный радиус: {initial_radius}")
    
    # Добавляем 5 точек (меньше 20)
    points = [
        Point(x=0.0, y=0.0, direction=Direction.UP),
        Point(x=0.1, y=0.0, direction=Direction.UP),
        Point(x=0.0, y=0.1, direction=Direction.UP),
        Point(x=0.1, y=0.1, direction=Direction.UP),
        Point(x=0.05, y=0.05, direction=Direction.UP),
    ]
    
    radii_history = [initial_radius]
    
    for i, point in enumerate(points):
        scatter.add_point(point)
        radii_history.append(scatter.scan_radius)
        print(f"После точки {i}: radius = {scatter.scan_radius:.4f}, points_since_last_full_recalc = {scatter.points_since_last_full_recalc}")
    
    # Проверяем, что радиус изменился не сильно (только локальные корректировки EWMA)
    max_change = max(abs(r - initial_radius) for r in radii_history)
    print(f"Максимальное изменение радиуса: {max_change:.4f}")
    
    # Радиус не должен измениться кардинально при добавлении < 20 точек
    assert max_change < initial_radius * 2, f"Радиус изменился слишком сильно: {max_change} (начальный: {initial_radius})"
    
    print("✅ Радиус изменился умеренно, как и ожидалось")


if __name__ == "__main__":
    print("=== Тест 1: Реальный сценарий слияния групп ===")
    test_real_group_merge_scenario()
    
    print(f"\n=== Тест 2: Поведение scan_radius с небольшим количеством точек ===")
    test_scan_radius_behavior_with_few_points()
