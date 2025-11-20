"""
Тест для демонстрации проблемы автоматического увеличения scan_radius k-NN алгоритмом
"""
import pytest
import numpy as np
from services.scatter.scatter import Scatter
from domain.models.point import Point
from domain.types.direction import Direction


def test_scan_radius_causes_unwanted_merging():
    """
    Демонстрирует проблему: k-NN алгоритм может создать слишком большой scan_radius,
    что приведет к нежелательному слиянию удаленных групп.
    """
    # ARRANGE - создаем сценарий с группами на разных расстояниях
    scatter = Scatter(
        min_group_size=3,
        scan_radius=0.1,  # Начинаем с маленького радиуса
        sector_size=6.0,
    )
    
    # Создаем несколько кластеров точек на разных расстояниях
    points = []
    
    # Кластер 1: плотно упакованные точки в левом углу
    cluster_1_base = (-1.0, -1.0)
    for i in range(4):
        x = cluster_1_base[0] + (i % 2) * 0.05
        y = cluster_1_base[1] + (i // 2) * 0.05
        points.append(Point(x=x, y=y, direction=Direction.UP, id=len(points)))
    
    # Кластер 2: плотно упакованные точки в правом углу
    cluster_2_base = (1.0, 1.0)
    for i in range(4):
        x = cluster_2_base[0] + (i % 2) * 0.05
        y = cluster_2_base[1] + (i // 2) * 0.05
        points.append(Point(x=x, y=y, direction=Direction.UP, id=len(points)))
    
    # Кластер 3: точки в центре (которые могут стать "мостом")
    center_points = [
        Point(x=0.0, y=0.0, direction=Direction.UP, id=len(points)),
        Point(x=0.1, y=0.1, direction=Direction.UP, id=len(points)+1),
    ]
    points.extend(center_points)
    
    # Добавляем точки в scatter
    for point in points:
        scatter.points.append(point)
    
    print(f"Исходный scan_radius: {scatter.scan_radius}")
    
    # ACT - вычисляем scan_radius через k-NN
    new_scan_radius = scatter.calculate_scan_radius_knn(target_neighbors=4)
    print(f"k-NN scan_radius: {new_scan_radius}")
    
    # Проверяем расстояния между кластерами
    cluster_1_points = points[:4]
    cluster_2_points = points[4:8]
    
    min_distance_between_clusters = float('inf')
    for p1 in cluster_1_points:
        for p2 in cluster_2_points:
            dist = p1.distance(p2)
            min_distance_between_clusters = min(min_distance_between_clusters, dist)
    
    print(f"Минимальное расстояние между кластерами: {min_distance_between_clusters:.3f}")
    print(f"k-NN scan_radius: {new_scan_radius:.3f}")
    
    # ПРОБЛЕМА: если scan_radius больше расстояния между кластерами,
    # то они могут быть соединены через промежуточные точки
    if new_scan_radius >= min_distance_between_clusters:
        print("🚨 ПРОБЛЕМА: scan_radius больше расстояния между кластерами!")
        print("   Это может привести к нежелательному слиянию удаленных групп")
        
        # Применяем новый радиус и проверяем соседство
        scatter.scan_radius = new_scan_radius
        scatter.prepare_neighbor_scanning()
        scatter.scan_all_points()
        
        # Проверяем, есть ли связи между кластерами
        connections_found = False
        for p1 in cluster_1_points:
            for sector, neighbor in p1.neighbors.items():
                if neighbor.id in [p.id for p in cluster_2_points]:
                    print(f"   Найдена прямая связь: точка {p1.id} -> точка {neighbor.id}")
                    connections_found = True
        
        # Проверяем связи через центральные точки
        center_connections_to_1 = False
        center_connections_to_2 = False
        
        for center_point in center_points:
            scatter.scan(center_point)
            for sector, neighbor in center_point.neighbors.items():
                if neighbor.id in [p.id for p in cluster_1_points]:
                    center_connections_to_1 = True
                    print(f"   Центральная точка {center_point.id} связана с кластером 1 (точка {neighbor.id})")
                if neighbor.id in [p.id for p in cluster_2_points]:
                    center_connections_to_2 = True
                    print(f"   Центральная точка {center_point.id} связана с кластером 2 (точка {neighbor.id})")
        
        if center_connections_to_1 and center_connections_to_2:
            print("   ⚠️ Центральные точки создают мост между удаленными кластерами!")
            
            # Теперь тестируем группировку
            scatter.group()
            
            # Анализируем результат группировки
            cluster_1_groups = set()
            cluster_2_groups = set()
            
            for point in cluster_1_points:
                if point.group_id >= 0:
                    cluster_1_groups.add(point.group_id)
            
            for point in cluster_2_points:
                if point.group_id >= 0:
                    cluster_2_groups.add(point.group_id)
            
            print(f"   Кластер 1 в группах: {cluster_1_groups}")
            print(f"   Кластер 2 в группах: {cluster_2_groups}")
            
            # Проверяем слияние
            if cluster_1_groups & cluster_2_groups:  # Пересечение множеств
                merged_groups = cluster_1_groups & cluster_2_groups
                print(f"   🔥 КРИТИЧЕСКАЯ ПРОБЛЕМА: Кластеры слились в группы {merged_groups}!")
                
                # Это демонстрирует проблему
                return True  # Проблема найдена
    
    return False  # Проблемы нет


def test_join_groups_around_distance_validation():
    """
    Тест проверяет, что join_groups_around не должен объединять группы,
    которые находятся на большом расстоянии друг от друга.
    """
    scatter = Scatter(min_group_size=3, scan_radius=0.5)
    
    # Создаем две удаленные группы
    from domain.models.group import Group
    
    group_1 = Group(id=0, direction=Direction.UP, min_size=3)
    group_2 = Group(id=1, direction=Direction.UP, min_size=3)
    
    # Группа 1: точки в левой части
    group_1_points = [
        Point(x=-1.0, y=0.0, direction=Direction.UP, id=0, group_id=0),
        Point(x=-0.95, y=0.05, direction=Direction.UP, id=1, group_id=0),
        Point(x=-1.05, y=-0.05, direction=Direction.UP, id=2, group_id=0),
    ]
    
    # Группа 2: точки в правой части  
    group_2_points = [
        Point(x=1.0, y=0.0, direction=Direction.UP, id=3, group_id=1),
        Point(x=0.95, y=0.05, direction=Direction.UP, id=4, group_id=1),
        Point(x=1.05, y=-0.05, direction=Direction.UP, id=5, group_id=1),
    ]
    
    # Промежуточная точка, которая может видеть обе группы (из-за большого scan_radius)
    bridge_point = Point(x=0.0, y=0.0, direction=Direction.UP, id=6, group_id=-1)
    
    # Добавляем точки в группы и scatter
    for point in group_1_points:
        group_1.add_point(point)
        scatter.points.append(point)
    
    for point in group_2_points:
        group_2.add_point(point)
        scatter.points.append(point)
    
    scatter.points.append(bridge_point)
    scatter.groups = [group_1, group_2]
    
    # Устанавливаем большой scan_radius (как может сделать k-NN)
    scatter.scan_radius = 1.5  # Достаточно большой, чтобы видеть обе группы
    
    scatter.prepare_neighbor_scanning()
    scatter.scan_all_points()
    
    print(f"Соседи промежуточной точки: {[n.id for n in bridge_point.neighbors.values()]}")
    
    # Проверяем, что промежуточная точка видит обе группы
    neighbor_groups = scatter.groups_of_neighbors(bridge_point)
    print(f"Группы соседей: {neighbor_groups}")
    
    if len(neighbor_groups) >= 2:
        print("Промежуточная точка видит несколько групп - потенциальная проблема!")
        
        # Вычисляем среднее расстояние между группами
        total_distance = 0
        count = 0
        for p1 in group_1_points:
            for p2 in group_2_points:
                total_distance += p1.distance(p2)
                count += 1
        
        avg_distance = total_distance / count
        print(f"Среднее расстояние между группами: {avg_distance:.3f}")
        print(f"Текущий scan_radius: {scatter.scan_radius}")
        
        # ПРЕДЛОЖЕНИЕ: добавить валидацию расстояния в join_groups_around
        if avg_distance > scatter.scan_radius * 1.5:  # Эвристика: группы слишком далеко
            print("✅ Группы слишком далеко друг от друга для объединения")
            print("   РЕКОМЕНДАЦИЯ: Добавить проверку расстояния в join_groups_around()")
            return True
        else:
            print("⚠️ Группы могут быть неправильно объединены")
            return False
    
    return False


if __name__ == "__main__":
    print("=== Тест 1: Проблема k-NN scan_radius ===")
    problem_found = test_scan_radius_causes_unwanted_merging()
    print(f"Проблема найдена: {problem_found}\n")
    
    print("=== Тест 2: Валидация расстояний в join_groups_around ===")
    validation_needed = test_join_groups_around_distance_validation()
    print(f"Нужна валидация: {validation_needed}")
