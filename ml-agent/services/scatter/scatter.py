import copy
import math
import os
from collections import deque
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, List, Optional, Tuple

import matplotlib.pyplot as plt
import numpy as np
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import MinMaxScaler, StandardScaler
from umap import UMAP

from domain.models.group import Group
from domain.models.point import Point


@dataclass
class Scatter:
    """
    Плоскость рассеяния для анализа паттернов движения цены.
    Содержит точки и группы точек, сформированные на основе их направлений.
    """

    min_group_size: int = field(
        default=3
    )  # Minimum number of points required to form a valid group

    scan_radius: float = field(
        default=1.0
    )  # Maximum distance to consider when scanning for neighbors

    sector_size: float = field(
        default=6.0
    )  # Size of each sector in degrees for neighbor scanning

    points: List["Point"] = field(
        default_factory=list
    )  # List of all points in the collection

    groups: List["Group"] = field(
        default_factory=list
    )  # List of all point groups in order of discovery

    next_group_id: int = field(default=1)  # Counter for generating unique group IDs

    points_since_last_full_recalc: int = field(
        default=0
    )  # Счетчик точек с последнего полного пересчета scan_radius

    sorted_x: List[Tuple[int, float]] = field(
        default_factory=list
    )  # Sorted list of points by x-coordinate (for efficient neighbor scanning)

    sorted_y: List[Tuple[int, float]] = field(
        default_factory=list
    )  # Sorted list of points by y-coordinate (for efficient neighbor scanning)

    feature_scaler: StandardScaler = field(default_factory=StandardScaler)

    coords_scaler: MinMaxScaler = field(
        default_factory=lambda: MinMaxScaler(feature_range=(-1, 1))
    )

    @classmethod
    def create_with_initial_data(
        cls,
        training_vectors: np.ndarray,
        reducer: UMAP,
        min_group_size: int = 3,
        sector_size: float = 6.0,
    ) -> "Scatter":
        """
        Creates a new Scatter instance with trained scalers.

        Args:
            training_vectors: Vectors to train scalers on
            reducer: Trained UMAP reducer
            min_group_size: Minimum size for valid groups
            sector_size: Size of sectors for neighbor scanning
        """
        # Создаем и обучаем скейлеры
        feature_scaler = StandardScaler()
        scaled_vectors = feature_scaler.fit_transform(training_vectors)

        # Получаем начальную проекцию
        initial_embedding = reducer.transform(scaled_vectors)

        # Создаем и обучаем скейлер координат
        coords_scaler = MinMaxScaler(feature_range=(-1, 1))
        coords_scaler.fit(np.asarray(initial_embedding))

        # Создаем экземпляр Scatter
        scatter = cls(
            min_group_size=min_group_size,
            sector_size=sector_size,
            feature_scaler=feature_scaler,
            coords_scaler=coords_scaler,
        )

        return scatter

    def get_last_id(self) -> int:
        """
        Returns the ID of the last point in the scatter.
        This is used to ensure that new points are added with unique IDs.
        """
        return len(self.points) if self.points else 0

    def add_point(self, point: "Point") -> None:
        """
        Добавляет точку на плоскость с заданными координатами и направлением.
        Реализует гибридную стратегию обновления scan_radius:
        - Каждые 20 точек: полный k-NN пересчет + пересканирование всех точек
        - Промежуточные точки: быстрое локальное уточнение EWMA

        Args:
            point: точка для добавления
        """
        point.id = self.get_last_id()

        self.sorted_x.append((point.id, point.x))
        self.sorted_y.append((point.id, point.y))

        self.points.append(point)
        self.points_since_last_full_recalc += 1

        # Каждые 20 точек: полный пересчет scan_radius
        if self.points_since_last_full_recalc >= 20 and len(self.points) >= 4:
            old_radius = self.scan_radius
            self.scan_radius = self.calculate_scan_radius_knn(target_neighbors=4)
            self.points_since_last_full_recalc = 0

            # Обновляем отсортированные списки
            self.sorted_x = sorted(
                [(p.id, p.x) for p in self.points], key=lambda x: x[1]
            )
            self.sorted_y = sorted(
                [(p.id, p.y) for p in self.points], key=lambda x: x[1]
            )

            # Пересканируем все существующие точки с новым scan_radius
            for existing_point in self.points:
                self.scan(existing_point)
        else:
            # Промежуточные точки: очень консервативное локальное уточнение
            # Используем еще меньший alpha для более плавного изменения
            old_radius = self.scan_radius
            self.scan_radius = self.estimate_local_scan_radius(point, alpha=0.05)

    def remove_last_point(self) -> None:
        """
        Removes the last point from the scatter.
        This is used to revert the last addition if needed.
        """
        if not self.points:
            return

        last_point = self.points.pop()
        self.sorted_x = [p for p in self.sorted_x if p[0] != last_point.id]
        self.sorted_y = [p for p in self.sorted_y if p[0] != last_point.id]

    def add_to_group(self, point: "Point", group_id: int) -> None:
        """
        Добавляет точку в группу по её ID.

        Args:
            point: Точка, которую нужно добавить в группу
            group_id: ID группы, в которую нужно добавить точку
        """

        # Ищем целевую группу по ID
        target_group = self.find_group_by_id(group_id)

        # Проверяем совместимость направлений перед добавлением
        if target_group is not None and target_group.direction != point.direction:
            return

        # Создаем группу, если она не существует
        if target_group is None:
            target_group = Group(
                id=group_id, direction=point.direction, min_size=self.min_group_size
            )
            self.groups.append(target_group)

        # Удаляем точку из всех групп, где она может быть
        for group in self.groups:
            if group is not None and point in group.points:
                group.points.remove(point)

        # Добавляем точку в целевую группу
        point.group_id = group_id
        target_group.add_point(point)

    def calculate_scan_radius_knn(self, target_neighbors: int = 4) -> float:
        """
        Вычисляет scan_radius как медиану расстояний до k-го ближайшего соседа.

        Args:
            target_neighbors: желаемое количество соседей

        Returns:
            Оптимальный scan_radius
        """
        if len(self.points) < target_neighbors + 1:
            return 0.1

        # Собираем координаты точек
        coordinates = np.array([[p.x, p.y] for p in self.points])

        # Находим k ближайших соседей для каждой точки
        k = min(
            target_neighbors + 1, len(coordinates)
        )  # +1 потому что точка сама себе сосед
        nbrs = NearestNeighbors(n_neighbors=k, algorithm="ball_tree").fit(coordinates)
        distances, indices = nbrs.kneighbors(coordinates)

        # Берем расстояния до k-го соседа (исключая саму точку)
        kth_distances = distances[
            :, -1
        ]  # Последний элемент - самый дальний из k соседей

        # Возвращаем медиану этих расстояний с небольшим запасом
        return float(np.median(kth_distances) * 1.2)

    def estimate_local_scan_radius(
        self, new_point: "Point", alpha: float = 0.1
    ) -> float:
        """
        Быстрая локальная оценка scan_radius на основе ближайших соседей новой точки.
        Использует EWMA (экспоненциально взвешенное скользящее среднее) для плавного обновления.

        Args:
            new_point: новая добавленная точка
            alpha: коэффициент обучения для EWMA (0.1 = медленное обновление)

        Returns:
            Обновленный scan_radius
        """
        if len(self.points) < 5:
            return self.scan_radius  # Недостаточно точек для оценки

        # Находим расстояния до ближайших соседей новой точки
        distances = []
        for existing_point in self.points:
            if existing_point.id != new_point.id:
                dist = math.sqrt(
                    (new_point.x - existing_point.x) ** 2
                    + (new_point.y - existing_point.y) ** 2
                )
                distances.append(dist)

        if not distances:
            return self.scan_radius

        # Сортируем и берем 4 ближайших
        distances.sort()
        k_nearest = distances[: min(4, len(distances))]

        # Локальная оценка радиуса
        local_radius = np.median(k_nearest) * 1.2

        # EWMA обновление: новый_радиус = alpha * локальная_оценка + (1-alpha) * старый_радиус
        updated_radius = alpha * local_radius + (1 - alpha) * self.scan_radius

        # Дополнительная защита: ограничиваем изменение радиуса до ±20% за одну итерацию
        max_change_factor = 0.2  # Максимальное изменение на 20%
        min_allowed = self.scan_radius * (1 - max_change_factor)
        max_allowed = self.scan_radius * (1 + max_change_factor)

        updated_radius = max(min_allowed, min(max_allowed, updated_radius))  # type: ignore

        return float(updated_radius)

    def prepare_neighbor_scanning(self) -> None:
        """
        Подготавливает данные для эффективного поиска соседей:
        - НЕ изменяет scan_radius (соблюдает логику 20-точечного пересчета из add_point)
        - Создает отсортированные списки координат для быстрого поиска

        Выполняется за один проход по всем точкам для оптимизации производительности.
        """
        if len(self.points) < 2:
            self.scan_radius = 1.0
            self.sorted_x = [(p.id, p.x) for p in self.points]
            self.sorted_y = [(p.id, p.y) for p in self.points]
            return

        # ИСПРАВЛЕНИЕ: НЕ пересчитываем scan_radius через k-NN!
        # Это нарушает логику 20-точечного пересчета из add_point()
        # scan_radius должен изменяться только через add_point() или явный вызов

        # Создаем отсортированные списки координат
        point_data_x = [(point.id, point.x) for point in self.points]
        point_data_y = [(point.id, point.y) for point in self.points]

        self.sorted_x = sorted(point_data_x, key=lambda x: x[1])
        self.sorted_y = sorted(point_data_y, key=lambda x: x[1])

    def scan(
        self,
        point: "Point",
    ) -> None:
        """
        Заполняет point.neighbors: Dict[int, Point]
        где ключ — угол (нижняя граница сектора, например 0, 6, 12), значение — ближайший сосед в этом секторе.
        Также определяет статус is_corrupted на основе направлений соседей в секторе ±90 градусов.

        Args:
            point: точка для сканирования соседей
        """
        point.neighbors.clear()
        point.is_corrupted = False

        # Сохраняем group_id из входной точки
        if len(self.points) > 0:
            # Ищем точку с тем же id
            for existing_point in self.points:
                if existing_point.id == point.id:
                    # Всегда сохраняем group_id из входной точки
                    point.group_id = existing_point.group_id
                    break

        x_min = point.x - self.scan_radius
        x_max = point.x + self.scan_radius
        y_min = point.y - self.scan_radius
        y_max = point.y + self.scan_radius

        # Находим индексы точек в пределах радиуса
        x_indices = set()
        y_indices = set()

        for idx, x in self.sorted_x:
            if x < x_min:
                continue
            if x > x_max:
                continue
            x_indices.add(idx)

        for idx, y in self.sorted_y:
            if y < y_min:
                continue
            if y > y_max:
                continue
            y_indices.add(idx)

        # Вычисляем те индексы, которые есть в обоих списках
        indices = x_indices.intersection(y_indices)
        if not indices:
            return

        for idx in indices:
            if idx == point.id:
                continue

            neighbor_point = self.points[idx]
            dist = point.distance(neighbor_point)

            if dist > self.scan_radius:
                continue

            angle = point.sector(neighbor_point, self.sector_size)

            # Если в секторе еще нет соседа или текущая точка ближе
            if angle not in point.neighbors:
                point.neighbors[angle] = neighbor_point
                continue

            # Если сосед с таким углом уже есть, проверяем расстояние
            if dist < point.distance(point.neighbors[angle]):
                # Если текущая точка ближе, заменяем соседа
                point.neighbors[angle] = neighbor_point

        point.corruption_check()

    def scan_all_points(self) -> None:
        """
        Scan for neighbors around all points in the collection.
        This updates the neighbors list for each point.
        """

        for point in self.points:
            self.scan(point)

    def get_point_by_id(self, id: int) -> Optional["Point"]:
        """
        Find a point by its ID.

        Args:
            id: ID of the point to find

        Returns:
            Point object if found, None otherwise
        """
        if 0 <= id < len(self.points):
            return self.points[id]
        return None

    def find_group_by_id(self, group_id: int) -> Optional["Group"]:
        """
        Находит группу по её ID.

        Args:
            group_id: ID группы для поиска

        Returns:
            Group объект если найден, None если не найден
        """
        for group in self.groups:
            if group is not None and group.id == group_id:
                return group
        return None

    def find_group_index_by_id(self, group_id: int) -> int:
        """
        Находит индекс группы в списке по её ID.

        Args:
            group_id: ID группы для поиска

        Returns:
            Индекс группы в списке или -1 если не найдена
        """
        for i, group in enumerate(self.groups):
            if group is not None and group.id == group_id:
                return i
        return -1

    def group_exists(self, group_id: int) -> bool:
        """
        Проверяет, существует ли группа с данным ID.

        Args:
            group_id: ID группы для проверки

        Returns:
            True если группа существует, False если нет
        """
        return self.find_group_by_id(group_id) is not None

    def deep_copy(self) -> "Scatter":
        """
        Creates a deep copy of the Scatter object.

        Returns:
            A new Scatter instance with copied data
        """
        # Create new scatter with same configuration
        new_scatter = Scatter(
            min_group_size=self.min_group_size,
            scan_radius=self.scan_radius,
            sector_size=self.sector_size,
            next_group_id=self.next_group_id,
            points_since_last_full_recalc=self.points_since_last_full_recalc,
        )

        # Deep copy scalers
        new_scatter.feature_scaler = copy.deepcopy(self.feature_scaler)
        new_scatter.coords_scaler = copy.deepcopy(self.coords_scaler)

        # Deep copy points
        new_scatter.points = []
        point_id_mapping = {}  # Mapping from old point id to new point

        for point in self.points:
            new_point = Point(
                x=point.x,
                y=point.y,
                direction=point.direction,
                id=point.id,
                group_id=point.group_id,
                is_corrupted=point.is_corrupted,
                neighbors={},  # Will be rebuilt
                sl=point.sl,
                tp=point.tp,
            )
            new_scatter.points.append(new_point)
            point_id_mapping[point.id] = new_point

        # Rebuild neighbors relationships
        for old_point, new_point in zip(self.points, new_scatter.points):
            for sector, neighbor in old_point.neighbors.items():
                if neighbor.id in point_id_mapping:
                    new_point.neighbors[sector] = point_id_mapping[neighbor.id]

        # Deep copy groups
        new_scatter.groups = []
        for group in self.groups:
            new_group = Group(
                id=group.id,
                direction=group.direction,
                min_size=group.min_size,
                points=[],
            )
            # Add points to new group using the mapping
            for point in group.points:
                if point.id in point_id_mapping:
                    new_group.points.append(point_id_mapping[point.id])

            new_scatter.groups.append(new_group)

        # Copy sorted lists
        new_scatter.sorted_x = self.sorted_x.copy()
        new_scatter.sorted_y = self.sorted_y.copy()

        return new_scatter

    def group(self) -> None:
        """
        Группирует точки с учётом новых правил включения
        """
        group_counter = 0
        self.groups = []  # Reset groups list

        for point in self.points:
            if point.group_id != -1 or point.is_corrupted:
                continue

            current_group = Group(
                id=group_counter,
                direction=point.direction,
                min_size=self.min_group_size,
            )
            point.group_id = group_counter
            current_group.add_point(point)
            queue = deque([point])

            while queue:
                current_point = queue.popleft()
                for _, neighbor in current_point.neighbors.items():
                    if neighbor.id in {p.id for p in current_group.points}:
                        continue
                    if (
                        neighbor.group_id != -1
                        or neighbor.direction != point.direction
                        or neighbor.is_corrupted
                        or (
                            neighbor.min_distance_to_counter_direction() > -1
                            and neighbor.min_distance_to_counter_direction()
                            < current_point.distance(neighbor)
                        )
                    ):
                        continue

                    current_group.add_point(neighbor)
                    neighbor.group_id = group_counter
                    queue.append(neighbor)

            if current_group.is_valid():
                self.groups.append(current_group)
            else:
                # If the group is not valid, mark all points as ungrouped
                for p in current_group.points:
                    p.group_id = -1
                # Очищаем список точек невалидной группы
                current_group.points.clear()

            # Всегда увеличиваем group_counter, независимо от валидности группы
            group_counter += 1
            self.next_group_id = group_counter

    def groups_of_neighbors(self, point: "Point") -> List[int]:
        groups_dict = {}

        for _, neighbor in point.neighbors.items():
            if neighbor.group_id > -1 and self.group_exists(neighbor.group_id):
                groups_dict[neighbor.group_id] = True

        return list(groups_dict.keys())

    def grouped_neighbors_count(self, point: "Point") -> List[Tuple[int, int]]:
        """
        Returns a list of tuples (group_id, count) for groups of neighbors around the point.
        """
        groups_count = {}

        for _, neighbor in point.neighbors.items():
            if neighbor.group_id > -1 and self.group_exists(neighbor.group_id):
                if neighbor.group_id not in groups_count:
                    groups_count[neighbor.group_id] = 0
                groups_count[neighbor.group_id] += 1

        return list(groups_count.items())

    def clean_group(self, group_id: int) -> None:
        """
        Clean the group with the given ID by removing all points from it.
        This is used to reset a group before adding new points to it.

        Args:
            group_id: ID of the group to clean
        """
        target_group = self.find_group_by_id(group_id)
        if target_group is None:
            return

        target_group.points.clear()
        for point in self.points:
            if point.group_id == group_id:
                point.group_id = -1

    def confirm_group(self, group_id: int) -> None:
        """
        Confirms the group with the given ID by checking if it has enough points.
        If the group is valid, it is marked as confirmed.

        Args:
            group_id: ID of the group to confirm
        """
        target_group = self.find_group_by_id(group_id)
        if target_group is None:
            return

        group_index = self.find_group_index_by_id(group_id)
        if group_index == -1:
            return

        if len(target_group.points) < target_group.min_size:
            for p in target_group.points:
                p.group_id = -1

            target_group.points.clear()

            # Удаляем группу из списка, если она последняя
            if group_index == len(self.groups) - 1:
                self.groups.pop()

    def join_groups_around(self, point: "Point") -> None:
        """
        Joins groups around the point based on its neighbors.
        This method checks the groups of neighbors and merges them if they are compatible.

        Args:
            point: The Point object whose neighbors will be checked for grouping
        """

        group_ids_around = self.groups_of_neighbors(point)

        if len(group_ids_around) < 2:
            return

        # Фильтруем только валидные group_id (существующие в списке групп)
        valid_group_ids = [
            gid for gid in group_ids_around if 0 <= gid < len(self.groups)
        ]

        if len(valid_group_ids) < 2:
            return

        # Показываем расстояния между группами
        target_group_points = [p for p in self.groups[valid_group_ids[0]].points]
        for merge_group_id in valid_group_ids[1:]:
            merge_group_points = [p for p in self.groups[merge_group_id].points]
            min_distance = float("inf")
            for p1 in target_group_points:
                for p2 in merge_group_points:
                    dist = p1.distance(p2)
                    min_distance = min(min_distance, dist)

        self.add_to_group(point, valid_group_ids[0])

        for group_id in valid_group_ids[1:]:
            group_points = list(self.groups[group_id].points)
            for group_point in group_points:
                self.add_to_group(group_point, valid_group_ids[0])

    def regroup(self, point: "Point") -> None:
        """
        Перегруппирует указанную точку и её соседей на основе текущих правил группировки.

        Метод выполняет следующие шаги:
        1. Сканирует соседей для указанной точки
        2. Проверяет испорченных соседей и реорганизует их группы
        3. Принимает решение о группировке точки на основе соседей:
            - Если есть несколько групп с тем же направлением - объединяет их
            - Если есть одна группа с тем же направлением - добавляет в неё
            - Если нет групп, но есть негруппированные соседи - создает новую группу

        Args:
            point: Point объект для перегруппировки
        """
        # Scan for neighbors
        self.scan(point)

        # Scan neighbors of the point to update their neighbor lists
        for _, neighbor in point.neighbors.items():
            self.scan(neighbor)

        # Сначала обрабатываем испорченных соседей с противоположным направлением
        for _, neighbor in point.neighbors.items():
            if point.direction != neighbor.direction and neighbor.is_corrupted:
                # print(f"  Переупорядочиваем группу {neighbor.group_id} из-за коррупции")
                self.group_rearrange(neighbor.group_id, neighbor)
                neighbor.group_id = -1

        # Получаем группы соседей с тем же направлением ОДИН раз
        same_direction_neighbors = [
            neighbor
            for _, neighbor in point.neighbors.items()
            if neighbor.direction == point.direction
        ]

        if not same_direction_neighbors:
            return  # Нет соседей с тем же направлением

        neighbor_groups = self.groups_of_neighbors(point)

        # Принимаем решение на основе количества групп соседей
        if len(neighbor_groups) > 1:
            # Case 2: Объединяем несколько групп
            self.join_groups_around(point)
        elif len(neighbor_groups) == 1:
            # Case 3: Добавляем в существующую группу
            valid_groups = [g_id for g_id in neighbor_groups if g_id >= 0]
            if valid_groups:
                self.add_to_group(point, valid_groups[0])
        else:
            # Case 4: Создаем новую группу с негруппированными соседями
            # Проверяем, есть ли негруппированные соседи с тем же направлением
            ungrouped_neighbors = [
                neighbor
                for neighbor in same_direction_neighbors
                if neighbor.group_id == -1 and not neighbor.is_corrupted
            ]

            if ungrouped_neighbors:
                self.add_to_group(point, self.next_group_id)
                self.add_neighbors_to_group(point, self.next_group_id)
                self.next_group_id += 1

    def add_neighbors_to_group(self, point: "Point", group_id: int) -> None:
        """
        Adds all neighbors of a point to the specified group.
        Adds all co-direction neighbors of the point neighbors to the group.

        Args:
            point: The Point object whose neighbors will be added
            group_id: ID of the group to which neighbors will be added
        """
        # Проверяем, что группа существует
        if group_id >= len(self.groups):
            # print(f"⚠️  Группа {group_id} не существует, пропускаем добавление соседей")
            return
        queue = deque([point])
        visited = set([point.id])  # Отслеживаем посещенные точки

        while queue:
            current_point = queue.popleft()
            for _, neighbor in current_point.neighbors.items():
                # Пропускаем если уже обработали эту точку
                if neighbor.id in visited:
                    continue

                if (
                    neighbor.group_id == group_id  # уже в целевой группе
                    or neighbor.direction
                    != current_point.direction  # разное направление
                    or neighbor.is_corrupted  # испорченная точка
                ):
                    continue

                self.add_to_group(neighbor, group_id)
                queue.append(neighbor)
                visited.add(neighbor.id)  # Помечаем как посещенную

    def group_rearrange(self, group_id: int, point: "Point") -> None:
        """
        Rearranges the group with the given ID by removing corrupted points.

        Args:
            group_id: ID of the group to rearrange
        """
        if group_id < 0 or group_id >= len(self.groups):
            return

        same = True
        buf = []
        gid = -1

        for point in self.groups[group_id].points:
            point.group_id = -1
            buf.append(point)

        for point in buf:
            if point.is_corrupted or point.group_id != -1:
                continue

            if same == True:
                gid = group_id
                self.clean_group(gid)
                same = False
            else:
                gid = self.next_group_id
                self.next_group_id += 1

            self.add_to_group(point, gid)
            self.add_neighbors_to_group(point, gid)
            self.confirm_group(gid)

        same = True

    def visualize(self, output_file: str, debug: bool = False) -> None:
        """
        Визуализирует точки и группы на плоскости рассеяния.

        Args:
            output_file: путь к выходному файлу
            debug: включить debug режим с дополнительной информацией
        """
        plt.figure(figsize=(12, 10))

        if debug:
            point_size = 20
            linewidth_corrupted = 2
            show_labels = True
            title_suffix = " (Debug Mode)"
        else:
            point_size = 10
            linewidth_corrupted = 1
            show_labels = False
            title_suffix = ""

        # Отрисовываем области групп
        for group in self.groups:
            if not group.points:  # Skip empty groups
                continue

            points = np.array([[p.x, p.y] for p in group.points])
            direction = group.direction  # All points in group have same direction

            if direction.name == "UP":
                border_color = "darkgreen"
            else:
                border_color = "darkred"

            # Рисуем линии между точками в порядке их добавления
            plt.plot(
                points[:, 0],
                points[:, 1],
                color=border_color,
                linewidth=2,
                alpha=0.9,
                zorder=1,  # чтобы линии были под точками
            )

            # Добавляем идентификатор группы (только в debug режиме)
            if show_labels:
                # Находим самую нижнюю точку группы
                bottom_point_idx = np.argmin(points[:, 1])
                label_x = points[bottom_point_idx, 0]
                label_y = points[bottom_point_idx, 1]

                plt.annotate(
                    f"Group {group.id}",
                    (label_x, label_y),
                    xytext=(0, -15),  # смещение на 15 пунктов вниз
                    textcoords="offset points",
                    ha="center",  # центрируем текст по горизонтали
                    va="top",  # выравнивание по верхнему краю
                    color=border_color,
                    fontsize=10,
                    fontweight="bold",
                    alpha=0.9,
                    zorder=2,
                )

        # Отрисовываем точки
        for point in self.points:
            # Определяем цвет точки в зависимости от направления
            if point.direction.name == "UP":
                color = "green"  # Зеленый для UP
            elif point.direction.name == "DOWN":
                color = "red"  # Красный для DOWN
            else:  # UNKNOWN или любое другое значение
                color = "gray"  # Серый для неизвестного направления
            alpha = (
                0.8
                if point.group_id >= 0
                else 0.5  # Исправлено: group_id >= 0 вместо > 0
            )  # Увеличиваем непрозрачность точек

            if point.is_corrupted:
                # Коррумпированные точки - незаполненные окружности
                plt.scatter(
                    point.x,
                    point.y,
                    facecolors="none",  # прозрачная заливка
                    edgecolors=color,  # цвет границы
                    alpha=alpha,
                    s=point_size,  # размер точек
                    marker="o",
                    linewidth=linewidth_corrupted,  # толщина границы
                )
            else:
                # Обычные точки - заполненные круги
                plt.scatter(
                    point.x, point.y, c=color, alpha=alpha, s=point_size, marker="o"
                )

            # Добавляем аннотацию с ID точки (только в debug режиме)
            if show_labels:
                plt.annotate(
                    f"{point.id}",  # текст аннотации - индекс точки
                    (point.x, point.y),  # координаты точки
                    xytext=(-4, -1),  # смещение текста относительно точки
                    textcoords="offset points",  # система координат для смещения
                    fontsize=5,  # размер шрифта
                    alpha=0.7,  # прозрачность текста
                )

        # Добавляем статистику
        total_points = len(self.points)
        points_in_groups = sum(
            1 for p in self.points if p.group_id >= 0
        )  # Исправлено: >= 0 вместо > 0
        num_groups = len(self.groups)
        up_groups = sum(1 for g in self.groups if g.points and g.direction.name == "UP")
        down_groups = num_groups - up_groups

        stats = (
            f"Total points: {total_points}\n"
            f"Points in groups: {points_in_groups}\n"
            f"Number of groups: {num_groups}\n"
            f"UP groups: {up_groups}\n"
            f"DOWN groups: {down_groups}"
        )

        plt.text(
            0.02,
            0.98,
            stats,
            transform=plt.gca().transAxes,
            verticalalignment="top",
            bbox=dict(boxstyle="round", facecolor="white", alpha=0.8),
        )

        plt.title(f"Scatter Points with Group Areas{title_suffix}")
        plt.grid(True, alpha=0.3)
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        plt.savefig(output_file, dpi=300, bbox_inches="tight")
        plt.close()
