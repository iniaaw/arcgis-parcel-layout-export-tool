# -*- coding: utf-8 -*-
import os

import arcpy


PROJECT_FIELD = "项目名称"
DISTRICT_FIELD = "分区名称"
COUNTY_FIELD = "县区名称"
TOWN_FIELD = "乡镇名称"
VILLAGE_FIELD = "村级名称"
AREA_VALUE_FIELD = "地块面积"
LAND_TYPE_FIELD = "二级地类名称"
NAME_FIELD = DISTRICT_FIELD
TEXT_VALUE_FIELDS = [
    PROJECT_FIELD,
    DISTRICT_FIELD,
    COUNTY_FIELD,
    TOWN_FIELD,
    VILLAGE_FIELD,
    AREA_VALUE_FIELD,
    LAND_TYPE_FIELD,
]
SHEET_FIELD = "图幅名"
GROUP_ID_FIELD = "GROUP_ID"
GROUP_NAME_FIELD = "GROUP_NAME"
SQUARE_METERS_PER_HECTARE = 10000.0
AREA_LINE_WRAP_CHARS = 38
FIXED_SCALE = 5000
TEXT_ELEMENT_NAME = "动态标志文本"
TEXT_BACKGROUND_ELEMENT_NAME = "动态标志文本背景框"
LEADER_WEDGE_ELEMENT_NAME = "动态标志牵引角"
LAYOUT_NAME_1 = "基本农田套合图"
LAYOUT_NAME_2 = "三区三线分布图"
IMAGE_LAYOUT_NAME = "2024年现状图"
IMAGE_EXTENSIONS = (".tif", ".tiff")


class Toolbox(object):
    def __init__(self):
        self.label = "宗地图斑布局出图工具箱"
        self.alias = "parcel_layout_export_tools"
        self.tools = [CenterFeatureInLayout]


class CenterFeatureInLayout(object):
    def __init__(self):
        self.label = "图斑固定比例尺多布局出图"
        self.description = (
            "在当前 ArcGIS Pro 项目中按勾选布局批量导出 JPG，"
            "支持两个图斑居中布局和固定 2024 年现状图影像布局。"
        )
        self.canRunInBackground = False

    def getParameterInfo(self):
        params = []

        param_feature_layer = arcpy.Parameter(
            displayName="输入图斑图层",
            name="feature_layer",
            datatype="GPFeatureLayer",
            parameterType="Required",
            direction="Input",
        )
        params.append(param_feature_layer)

        param_export_layout_1 = arcpy.Parameter(
            displayName="输出基本农田套合图",
            name="export_layout_1",
            datatype="GPBoolean",
            parameterType="Optional",
            direction="Input",
        )
        param_export_layout_1.value = True
        params.append(param_export_layout_1)

        param_export_layout_2 = arcpy.Parameter(
            displayName="输出三区三线分布图",
            name="export_layout_2",
            datatype="GPBoolean",
            parameterType="Optional",
            direction="Input",
        )
        param_export_layout_2.value = True
        params.append(param_export_layout_2)

        param_export_image_layout = arcpy.Parameter(
            displayName="输出2024年现状图",
            name="export_image_layout",
            datatype="GPBoolean",
            parameterType="Optional",
            direction="Input",
        )
        param_export_image_layout.value = True
        params.append(param_export_image_layout)

        param_image_folder = arcpy.Parameter(
            displayName="影像文件夹",
            name="image_folder",
            datatype="DEFolder",
            parameterType="Optional",
            direction="Input",
        )
        params.append(param_image_folder)

        param_leader_wedge_width = arcpy.Parameter(
            displayName="牵引角底边宽度厘米",
            name="leader_wedge_width_cm",
            datatype="GPDouble",
            parameterType="Optional",
            direction="Input",
        )
        param_leader_wedge_width.value = 1
        params.append(param_leader_wedge_width)

        param_bubble_clearance = arcpy.Parameter(
            displayName="气泡避让距离厘米",
            name="bubble_clearance_cm",
            datatype="GPDouble",
            parameterType="Optional",
            direction="Input",
        )
        param_bubble_clearance.value = 2
        params.append(param_bubble_clearance)

        param_bubble_page_margin = arcpy.Parameter(
            displayName="气泡页面留边厘米",
            name="bubble_page_margin_cm",
            datatype="GPDouble",
            parameterType="Optional",
            direction="Input",
        )
        param_bubble_page_margin.value = 0.5
        params.append(param_bubble_page_margin)

        param_output_folder = arcpy.Parameter(
            displayName="输出文件夹",
            name="output_folder",
            datatype="DEFolder",
            parameterType="Required",
            direction="Input",
        )
        params.append(param_output_folder)

        param_selected_only = arcpy.Parameter(
            displayName="仅处理当前图层记录",
            name="selected_only",
            datatype="GPBoolean",
            parameterType="Optional",
            direction="Input",
        )
        param_selected_only.value = True
        params.append(param_selected_only)

        self._update_enabled_parameters(params)
        return params

    def isLicensed(self):
        return True

    def updateParameters(self, parameters):
        self._update_enabled_parameters(parameters)
        return

    def execute(self, parameters, messages):
        feature_layer = parameters[0].valueAsText
        export_layout_1 = self._parameter_as_bool(parameters[1], True)
        export_layout_2 = self._parameter_as_bool(parameters[2], True)
        export_image_layout = self._parameter_as_bool(parameters[3], True)
        image_folder = parameters[4].valueAsText
        leader_wedge_width_cm = 1.0
        bubble_clearance_cm = 2.0
        bubble_page_margin_cm = 0.5
        output_folder = parameters[8].valueAsText
        selected_only = self._parameter_as_bool(parameters[9], True)

        if not any([export_layout_1, export_layout_2, export_image_layout]):
            raise arcpy.ExecuteError("请至少勾选一个输出布局。")

        if export_image_layout:
            leader_wedge_width_cm = self._parameter_as_float(parameters[5], 1.0)
            bubble_clearance_cm = self._parameter_as_float(parameters[6], 2.0)
            bubble_page_margin_cm = self._parameter_as_float(parameters[7], 0.5)
            if not image_folder:
                raise arcpy.ExecuteError("已勾选输出2024年现状图，请选择影像文件夹。")
            if not os.path.isdir(image_folder):
                raise arcpy.ExecuteError("影像文件夹不存在: {0}".format(image_folder))
            if leader_wedge_width_cm <= 0:
                raise arcpy.ExecuteError("牵引角底边宽度厘米必须大于 0。")
            if bubble_clearance_cm < 0:
                raise arcpy.ExecuteError("气泡避让距离厘米不能小于 0。")
            if bubble_page_margin_cm < 0:
                raise arcpy.ExecuteError("气泡页面留边厘米不能小于 0。")
        if not os.path.exists(output_folder):
            os.makedirs(output_folder)

        required_fields = list(TEXT_VALUE_FIELDS)
        if export_image_layout:
            required_fields.append(SHEET_FIELD)
        field_name_map = self._resolve_required_fields(feature_layer, required_fields)

        aprx = arcpy.mp.ArcGISProject("CURRENT")
        standard_layouts = []
        if export_layout_1:
            standard_layouts.append(self._prepare_layout_context(aprx, LAYOUT_NAME_1))
        if export_layout_2:
            standard_layouts.append(self._prepare_layout_context(aprx, LAYOUT_NAME_2))

        image_layout = None
        if export_image_layout:
            image_layout = self._prepare_layout_context(aprx, IMAGE_LAYOUT_NAME)
            self._prepare_leader_line_context(image_layout)
            self._prepare_bubble_background_context(image_layout)

        layouts = standard_layouts + ([image_layout] if image_layout else [])

        feature_desc = arcpy.Describe(feature_layer)
        oid_field = feature_desc.OIDFieldName
        field_list = [oid_field] + [field_name_map[field_name] for field_name in TEXT_VALUE_FIELDS]
        if export_image_layout:
            field_list.append(field_name_map[SHEET_FIELD])
        field_list.append("SHAPE@")
        total_count = int(arcpy.management.GetCount(feature_layer).getOutput(0))
        if total_count == 0:
            raise arcpy.ExecuteError("输入图层当前没有可处理的图斑记录。")

        records = self._read_feature_records(feature_layer, field_list, export_image_layout)
        group_records = self._build_group_records(records, export_image_layout)
        image_lookup = None
        if export_image_layout:
            image_lookup = self._build_image_lookup(image_folder)
            self._validate_required_images(group_records, image_lookup)

        processed = 0
        skipped = 0

        messages.addMessage("固定比例尺: 1:{0}".format(int(FIXED_SCALE)))
        messages.addMessage("固定出图命名字段: {0}".format(NAME_FIELD))
        messages.addMessage("固定气泡文本字段: {0}".format("、".join(TEXT_VALUE_FIELDS)))
        messages.addMessage("固定文本元素: {0}".format(TEXT_ELEMENT_NAME))
        messages.addMessage("固定布局1: {0}".format(LAYOUT_NAME_1))
        messages.addMessage("固定布局2: {0}".format(LAYOUT_NAME_2))
        messages.addMessage("输出{0}: {1}".format(LAYOUT_NAME_1, "是" if export_layout_1 else "否"))
        messages.addMessage("输出{0}: {1}".format(LAYOUT_NAME_2, "是" if export_layout_2 else "否"))
        messages.addMessage("输出{0}: {1}".format(IMAGE_LAYOUT_NAME, "是" if export_image_layout else "否"))
        if export_image_layout:
            messages.addMessage("固定图幅名字段: {0}".format(SHEET_FIELD))
            messages.addMessage("固定影像布局: {0}".format(IMAGE_LAYOUT_NAME))
            messages.addMessage("固定背景文本元素: {0}".format(TEXT_BACKGROUND_ELEMENT_NAME))
            messages.addMessage("固定牵引角图形元素: {0}".format(LEADER_WEDGE_ELEMENT_NAME))
            messages.addMessage("牵引角底边宽度: {0} 厘米".format(leader_wedge_width_cm))
            messages.addMessage("气泡避让距离: {0} 厘米".format(bubble_clearance_cm))
            messages.addMessage("气泡页面留边: {0} 厘米".format(bubble_page_margin_cm))
            messages.addMessage("影像文件夹: {0}".format(image_folder))
        if selected_only:
            messages.addMessage("当前按输入图层的现有记录处理；如果图层带选择集，则仅处理选中图斑。")
        else:
            messages.addMessage("当前按输入图层全部记录处理。")

        export_layers = []
        temp_data_paths = []
        image_text_exports = {}
        try:
            merged_feature_class = self._create_merged_group_feature_class(
                group_records,
                feature_desc,
            )
            temp_data_paths.append(merged_feature_class)

            for context in layouts:
                export_layer = self._add_temp_merged_export_layer(
                    context["target_map"],
                    merged_feature_class,
                    context["layout"].name,
                    messages,
                )
                context["export_layer"] = export_layer
                export_layers.append((context["target_map"], export_layer))

            group_id_delimited = arcpy.AddFieldDelimiters(merged_feature_class, GROUP_ID_FIELD)

            for record in group_records:
                group_id = record["group_id"]
                map_name = record["name"]
                sheet_name = record["sheet"]
                geom = record["geometry"]

                if geom is None or self._is_empty_geometry(geom):
                    arcpy.AddWarning("分区合并几何为空，跳过 {0}".format(map_name))
                    skipped += 1
                    continue

                current_image_layer = None
                try:
                    feature_name = map_name if map_name not in (None, "") else group_id
                    for context in standard_layouts:
                        context["export_layer"].definitionQuery = "{0} = {1}".format(group_id_delimited, group_id)
                        context["text_element"].text = self._build_bubble_text(record, context["layout"].name)

                        export_geom = self._project_geometry_to_target(geom, context["target_sr"])
                        safe_name = self._sanitize_filename(
                            u"{0}_{1}".format(feature_name, context["layout"].name)
                        )
                        out_jpg = os.path.join(output_folder, safe_name + ".jpg")

                        context["map_frame"].camera.setExtent(export_geom.extent)
                        context["map_frame"].camera.scale = FIXED_SCALE

                        context["layout"].exportToJPEG(out_jpg, resolution=300, jpeg_quality=100)
                        messages.addMessage("已输出: {0}".format(out_jpg))
                        processed += 1

                    if image_layout:
                        image_layout["export_layer"].definitionQuery = "{0} = {1}".format(group_id_delimited, group_id)
                        bubble_text = self._build_bubble_text(record, image_layout["layout"].name)
                        image_layout["text_element"].text = bubble_text
                        image_layout["background_text_element"].text = bubble_text

                        image_path = image_lookup[self._normalize_sheet_key(sheet_name)]
                        current_image_layer = self._add_temp_image_layer(
                            image_layout["target_map"],
                            image_layout["export_layer"],
                            image_path,
                            messages,
                        )
                        image_extent = self._get_layer_extent(current_image_layer, image_path)
                        image_extent = self._project_extent_to_target(image_extent, image_layout["target_sr"])

                        safe_name = self._sanitize_filename(
                            u"{0}_{1}".format(feature_name, image_layout["layout"].name)
                        )
                        out_jpg = os.path.join(output_folder, safe_name + ".jpg")

                        image_layout["map_frame"].camera.setExtent(image_extent)
                        image_layout["map_frame"].camera.scale = FIXED_SCALE
                        anchor_point = self._get_feature_anchor_point(geom, image_layout["target_sr"])
                        layout_point = self._map_point_to_layout_point(
                            image_layout["map_frame"],
                            anchor_point,
                            messages,
                        )
                        if layout_point:
                            parcel_radius = self._get_feature_layout_radius(
                                geom,
                                image_layout["target_sr"],
                                image_layout["map_frame"],
                                layout_point,
                                messages,
                            )
                            self._position_text_around_feature(
                                image_layout,
                                layout_point,
                                parcel_radius,
                                bubble_clearance_cm,
                                bubble_page_margin_cm,
                                messages,
                            )
                            self._sync_background_text_to_foreground(image_layout)
                            self._update_leader_wedge(
                                image_layout,
                                layout_point,
                                leader_wedge_width_cm,
                                messages,
                            )
                        else:
                            self._sync_background_text_to_foreground(image_layout)

                        image_layout["layout"].exportToJPEG(out_jpg, resolution=300, jpeg_quality=100)
                        messages.addMessage("已输出: {0}".format(out_jpg))
                        processed += 1
                        self._add_image_text_export_entry(image_text_exports, record, bubble_text)
                except arcpy.ExecuteError:
                    raise
                except Exception as exc:
                    arcpy.AddWarning("导出失败 分区={0} - {1}".format(map_name, str(exc)))
                    skipped += 1
                finally:
                    if current_image_layer is not None and image_layout is not None:
                        self._remove_temp_export_layer(image_layout["target_map"], current_image_layer)

            if image_text_exports:
                self._write_image_text_exports(output_folder, image_text_exports, messages)
        finally:
            for context in layouts:
                context["text_element"].text = context["original_text"]
                try:
                    context["text_element"].elementPositionX = context["original_text_x"]
                    context["text_element"].elementPositionY = context["original_text_y"]
                except Exception:
                    pass
                background_text = context.get("background_text_element")
                if background_text is not None:
                    background_text.text = context["original_background_text"]
                    try:
                        background_text.elementPositionX = context["original_background_text_x"]
                        background_text.elementPositionY = context["original_background_text_y"]
                    except Exception:
                        pass
            for target_map, export_layer in export_layers:
                self._remove_temp_export_layer(target_map, export_layer)
            for temp_data_path in temp_data_paths:
                if temp_data_path and arcpy.Exists(temp_data_path):
                    try:
                        arcpy.management.Delete(temp_data_path)
                    except Exception:
                        pass

        messages.addMessage("处理完成。")
        messages.addMessage("成功导出: {0}".format(processed))
        messages.addMessage("跳过/失败: {0}".format(skipped))

    def _prepare_layout_context(self, aprx, layout_name):
        layout = self._find_layout(aprx, layout_name)
        map_frame = self._find_single_mapframe(layout)
        text_element = self._find_text_element(layout, TEXT_ELEMENT_NAME)
        target_map = getattr(map_frame, "map", None)
        if not target_map:
            raise arcpy.ExecuteError("布局 {0} 中的地图框未关联地图。".format(layout.name))

        return {
            "layout": layout,
            "map_frame": map_frame,
            "text_element": text_element,
            "target_map": target_map,
            "target_sr": getattr(target_map, "spatialReference", None),
            "original_text": text_element.text,
            "original_text_x": text_element.elementPositionX,
            "original_text_y": text_element.elementPositionY,
            "export_layer": None,
            "leader_wedge_element": None,
            "background_text_element": None,
        }

    def _prepare_leader_line_context(self, context):
        context["leader_wedge_element"] = self._find_graphic_element(
            context["layout"],
            LEADER_WEDGE_ELEMENT_NAME,
        )

    def _prepare_bubble_background_context(self, context):
        background_text = self._find_text_element(
            context["layout"],
            TEXT_BACKGROUND_ELEMENT_NAME,
        )
        context["background_text_element"] = background_text
        context["original_background_text"] = background_text.text
        context["original_background_text_x"] = background_text.elementPositionX
        context["original_background_text_y"] = background_text.elementPositionY

    def _centimeters_to_layout_units(self, layout, centimeters):
        units = self._normalize_text(getattr(layout, "pageUnits", ""))
        value = float(centimeters)

        if "millimeter" in units or units in ("毫米", "mm"):
            return value * 10.0
        if "inch" in units or units in ("英寸", "in"):
            return value / 2.54
        if "point" in units or units in ("点", "pt"):
            return value / 2.54 * 72.0
        if "meter" in units and "centi" not in units:
            return value / 100.0

        return value

    def _update_enabled_parameters(self, parameters):
        try:
            parameters[4].enabled = self._parameter_as_bool(parameters[3], True)
            parameters[5].enabled = self._parameter_as_bool(parameters[3], True)
            parameters[6].enabled = self._parameter_as_bool(parameters[3], True)
            parameters[7].enabled = self._parameter_as_bool(parameters[3], True)
        except Exception:
            return

    def _read_feature_records(self, feature_layer, field_list, include_sheet):
        records = []
        with arcpy.da.SearchCursor(feature_layer, field_list) as cursor:
            for row in cursor:
                if include_sheet:
                    oid, project_name, district_name, county_name, town_name, village_name, area_value, land_type, sheet, geom = row
                else:
                    oid, project_name, district_name, county_name, town_name, village_name, area_value, land_type, geom = row
                    sheet = None

                records.append(
                    {
                        "oid": oid,
                        "name": district_name,
                        "project_name": project_name,
                        "district_name": district_name,
                        "county_name": county_name,
                        "town_name": town_name,
                        "village_name": village_name,
                        "area_value": area_value,
                        "land_type": land_type,
                        "sheet": sheet,
                        "geometry": geom,
                    }
                )
        return records

    def _build_group_records(self, records, include_sheet):
        groups = []
        group_by_name = {}

        for record in records:
            district_name = record.get("district_name")
            if self._text_value_is_empty(district_name):
                raise arcpy.ExecuteError("OID={0} 的必需字段值为空: {1}".format(record.get("oid"), DISTRICT_FIELD))

            group_key = self._format_text_value(district_name)
            if group_key not in group_by_name:
                group = {
                    "group_id": len(groups) + 1,
                    "name": group_key,
                    "district_name": group_key,
                    "project_name": record.get("project_name"),
                    "county_name": record.get("county_name"),
                    "town_name": record.get("town_name"),
                    "village_name": record.get("village_name"),
                    "sheet": record.get("sheet"),
                    "oid_list": [],
                    "geometry": None,
                    "total_area": 0.0,
                    "land_type_areas": [],
                    "land_type_index": {},
                }
                groups.append(group)
                group_by_name[group_key] = group
            else:
                group = group_by_name[group_key]

            group["oid_list"].append(record.get("oid"))
            self._validate_group_text_value(group, record, PROJECT_FIELD, "project_name")
            self._validate_group_text_value(group, record, COUNTY_FIELD, "county_name")
            self._validate_group_text_value(group, record, TOWN_FIELD, "town_name")
            self._validate_group_text_value(group, record, VILLAGE_FIELD, "village_name")

            area_value = self._parse_area_value(record.get("area_value"), record.get("oid"))
            land_type = record.get("land_type")
            if self._text_value_is_empty(land_type):
                raise arcpy.ExecuteError("OID={0} 的必需字段值为空: {1}".format(record.get("oid"), LAND_TYPE_FIELD))
            land_type_text = self._format_text_value(land_type)

            group["total_area"] += area_value
            if land_type_text not in group["land_type_index"]:
                group["land_type_index"][land_type_text] = len(group["land_type_areas"])
                group["land_type_areas"].append({"name": land_type_text, "area": 0.0})
            group["land_type_areas"][group["land_type_index"][land_type_text]]["area"] += area_value

            geom = record.get("geometry")
            if geom is None or self._is_empty_geometry(geom):
                raise arcpy.ExecuteError("OID={0} 的图斑几何为空，无法按分区合并。".format(record.get("oid")))
            if group["geometry"] is None:
                group["geometry"] = geom
            else:
                group["geometry"] = group["geometry"].union(geom)

            if include_sheet:
                self._validate_group_sheet_value(group, record)

        for group in groups:
            group.pop("land_type_index", None)
            if self._text_value_is_empty(group.get("project_name")):
                raise arcpy.ExecuteError("分区 {0} 的必需字段值为空: {1}".format(group["name"], PROJECT_FIELD))
            if self._text_value_is_empty(group.get("county_name")):
                raise arcpy.ExecuteError("分区 {0} 的必需字段值为空: {1}".format(group["name"], COUNTY_FIELD))
            if self._text_value_is_empty(group.get("town_name")):
                raise arcpy.ExecuteError("分区 {0} 的必需字段值为空: {1}".format(group["name"], TOWN_FIELD))
            if self._text_value_is_empty(group.get("village_name")):
                raise arcpy.ExecuteError("分区 {0} 的必需字段值为空: {1}".format(group["name"], VILLAGE_FIELD))

        return groups

    def _validate_group_text_value(self, group, record, field_label, record_key):
        value = record.get(record_key)
        if self._text_value_is_empty(value):
            raise arcpy.ExecuteError("OID={0} 的必需字段值为空: {1}".format(record.get("oid"), field_label))

        value_text = self._format_text_value(value)
        group_value = group.get(record_key)
        if self._text_value_is_empty(group_value):
            group[record_key] = value_text
            return

        if self._format_text_value(group_value) != value_text:
            raise arcpy.ExecuteError(
                "分区 {0} 内字段 {1} 存在不同值，无法合并: {2}、{3}".format(
                    group["name"],
                    field_label,
                    self._format_text_value(group_value),
                    value_text,
                )
            )

    def _validate_group_sheet_value(self, group, record):
        sheet_value = record.get("sheet")
        if self._text_value_is_empty(sheet_value):
            raise arcpy.ExecuteError("OID={0} 的 {1} 为空，无法匹配影像。".format(record.get("oid"), SHEET_FIELD))

        sheet_text = self._format_text_value(sheet_value)
        group_sheet = group.get("sheet")
        if self._text_value_is_empty(group_sheet):
            group["sheet"] = sheet_text
            return

        if self._normalize_sheet_key(group_sheet) != self._normalize_sheet_key(sheet_text):
            raise arcpy.ExecuteError(
                "分区 {0} 内存在多个不同 {1}，无法确定 2024 年现状图影像: {2}、{3}".format(
                    group["name"],
                    SHEET_FIELD,
                    self._format_text_value(group_sheet),
                    sheet_text,
                )
            )

    def _parse_area_value(self, value, oid):
        if self._text_value_is_empty(value):
            raise arcpy.ExecuteError("OID={0} 的必需字段值为空: {1}".format(oid, AREA_VALUE_FIELD))

        try:
            return float(u"{0}".format(value).replace(",", "").strip()) / SQUARE_METERS_PER_HECTARE
        except Exception:
            raise arcpy.ExecuteError(
                "OID={0} 的 {1} 不是有效数字: {2}".format(oid, AREA_VALUE_FIELD, value)
            )

    def _build_bubble_text(self, record, layout_name):
        values = {
            PROJECT_FIELD: record.get("project_name"),
            DISTRICT_FIELD: record.get("district_name"),
            COUNTY_FIELD: record.get("county_name"),
            TOWN_FIELD: record.get("town_name"),
            VILLAGE_FIELD: record.get("village_name"),
        }
        empty_fields = []
        for field_name, value in values.items():
            if self._text_value_is_empty(value):
                empty_fields.append(field_name)

        if empty_fields:
            raise arcpy.ExecuteError(
                "OID={0} 的必需字段值为空: {1}".format(
                    record.get("oid"),
                    "、".join(empty_fields),
                )
            )

        project_line = "项目名称：{0}建设项目（{1}）".format(
            self._format_text_value(values[PROJECT_FIELD]),
            self._format_text_value(values[DISTRICT_FIELD]),
        )
        area_line = "面  积：{0}".format(self._build_area_summary_text(record))
        lines = [
            project_line,
            "权  属：{0}{1}{2}".format(
                self._format_text_value(values[COUNTY_FIELD]),
                self._format_text_value(values[TOWN_FIELD]),
                self._format_text_value(values[VILLAGE_FIELD]),
            ),
        ]
        lines.extend(
            self._wrap_area_line(
                area_line,
                len(project_line),
                AREA_LINE_WRAP_CHARS,
            )
        )
        lines.append("（该项目不占用基本农田）")

        if layout_name == LAYOUT_NAME_1:
            lines[-1] += "（蓝线为项目占地位置）"
        elif layout_name == LAYOUT_NAME_2:
            lines[-1] += "（红线为项目占地位置）"

        return "\n".join(lines)

    def _build_area_summary_text(self, record):
        total_text = self._format_area_number(record.get("total_area", 0.0))
        parts = []
        for item in record.get("land_type_areas", []):
            parts.append(
                "{0}{1}公顷".format(
                    item["name"],
                    self._format_area_number(item["area"]),
                )
            )

        if parts:
            return "总规模{0}公顷，其中{1}".format(total_text, "、".join(parts))
        return "总规模{0}公顷".format(total_text)

    def _format_area_number(self, value):
        text = "{0:.4f}".format(float(value))
        return text.rstrip("0").rstrip(".")

    def _add_image_text_export_entry(self, image_text_exports, record, bubble_text):
        project_name = self._format_text_value(record.get("project_name"))
        image_text_exports.setdefault(project_name, []).append(bubble_text)

    def _write_image_text_exports(self, output_folder, image_text_exports, messages):
        for project_name, text_items in image_text_exports.items():
            if not text_items:
                continue

            safe_name = self._sanitize_filename(project_name)
            out_txt = os.path.join(output_folder, safe_name + ".txt")
            with open(out_txt, "w", encoding="utf-8-sig") as text_file:
                text_file.write("\n\n".join(text_items))
                text_file.write("\n")
            messages.addMessage("已输出文本: {0}".format(out_txt))

    def _wrap_text_line(self, text, max_chars):
        value = u"{0}".format(text)
        if max_chars <= 0 or len(value) <= max_chars:
            return [value]

        lines = []
        start = 0
        while start < len(value):
            end = self._adjust_wrap_end_for_number(value, start, start + max_chars)
            lines.append(value[start:end])
            start = end
        return lines

    def _adjust_wrap_end_for_number(self, text, start, end):
        if end >= len(text):
            return len(text)

        if not (self._is_number_char(text[end - 1]) and self._is_number_char(text[end])):
            return end

        adjusted_end = end - 1
        while adjusted_end > start and self._is_number_char(text[adjusted_end - 1]):
            adjusted_end -= 1

        if adjusted_end > start:
            return adjusted_end

        adjusted_end = end
        while adjusted_end < len(text) and self._is_number_char(text[adjusted_end]):
            adjusted_end += 1
        return adjusted_end

    def _is_number_char(self, value):
        return value.isdigit() or value in (".", ",")

    def _wrap_area_line(self, text, reference_chars, wrap_chars):
        value = u"{0}".format(text)
        if len(value) <= int(reference_chars):
            return [value]
        return self._wrap_text_line(value, wrap_chars)

    def _build_image_lookup(self, image_folder):
        candidates = {}
        for file_name in os.listdir(image_folder):
            image_path = os.path.join(image_folder, file_name)
            if not os.path.isfile(image_path):
                continue

            stem, ext = os.path.splitext(file_name)
            if ext.lower() not in IMAGE_EXTENSIONS:
                continue

            key = self._normalize_sheet_key(stem)
            candidates.setdefault(key, []).append(image_path)

        duplicates = []
        for key, paths in candidates.items():
            if len(paths) > 1:
                duplicates.append("{0}: {1}".format(key, "、".join([os.path.basename(path) for path in paths])))
        if duplicates:
            raise arcpy.ExecuteError(
                "影像文件夹内存在重复图幅名，无法确定唯一影像: {0}".format("；".join(duplicates))
            )

        return dict((key, paths[0]) for key, paths in candidates.items())

    def _validate_required_images(self, records, image_lookup):
        missing = []
        empty_groups = []
        seen_missing = set()
        for record in records:
            sheet_name = record["sheet"]
            if sheet_name in (None, "") or self._normalize_sheet_key(sheet_name) == "":
                empty_groups.append(record["name"])
                continue

            key = self._normalize_sheet_key(sheet_name)
            if key not in image_lookup and key not in seen_missing:
                missing.append(u"{0}".format(sheet_name))
                seen_missing.add(key)

        if empty_groups:
            raise arcpy.ExecuteError(
                "以下分区的 {0} 为空，无法匹配影像: {1}".format(
                    SHEET_FIELD, "、".join([u"{0}".format(name) for name in empty_groups])
                )
            )

        if missing:
            raise arcpy.ExecuteError(
                "影像文件夹中未找到以下图幅名对应的 .tif/.tiff: {0}".format("、".join(missing))
            )

    def _find_layout(self, aprx, layout_name):
        target = self._normalize_text(layout_name)
        layouts = aprx.listLayouts()
        for layout in layouts:
            if self._normalize_text(layout.name) == target:
                return layout

        raise arcpy.ExecuteError(
            "未找到布局: {0}。当前项目中的布局有: {1}".format(
                layout_name, "、".join([layout.name for layout in layouts])
            )
        )

    def _find_single_mapframe(self, layout):
        mapframes = layout.listElements("MAPFRAME_ELEMENT")
        if len(mapframes) == 1:
            return mapframes[0]

        if len(mapframes) == 0:
            raise arcpy.ExecuteError("布局 {0} 中没有地图框元素。".format(layout.name))

        available = []
        for element in mapframes:
            linked_map = getattr(element, "map", None)
            linked_name = linked_map.name if linked_map else "无"
            available.append("{0} (关联地图: {1})".format(element.name, linked_name))

        raise arcpy.ExecuteError(
            "布局 {0} 中存在多个地图框，工具无法自动判断，应先保留一个地图框。当前地图框有: {1}".format(
                layout.name, "、".join(available)
            )
        )

    def _find_text_element(self, layout, text_element_name):
        target = self._normalize_text(text_element_name)
        text_elements = layout.listElements("TEXT_ELEMENT")
        for element in text_elements:
            if self._normalize_text(element.name) == target:
                return element

        available = [element.name for element in text_elements]
        raise arcpy.ExecuteError(
            "布局 {0} 中未找到文本元素: {1}。当前文本元素有: {2}".format(
                layout.name, text_element_name, "、".join(available)
            )
        )

    def _find_graphic_element(self, layout, graphic_element_name):
        target = self._normalize_text(graphic_element_name)
        graphic_elements = layout.listElements("GRAPHIC_ELEMENT")
        matches = []
        for element in graphic_elements:
            if self._normalize_text(element.name) == target:
                matches.append(element)

        if len(matches) == 1:
            return matches[0]

        available = [element.name for element in graphic_elements]
        if len(matches) == 0:
            raise arcpy.ExecuteError(
                "布局 {0} 中未找到图形元素: {1}。当前图形元素有: {2}".format(
                    layout.name, graphic_element_name, "、".join(available)
                )
            )

        raise arcpy.ExecuteError(
            "布局 {0} 中存在多个名为 {1} 的图形元素，请只保留一个。".format(
                layout.name, graphic_element_name
            )
        )

    def _resolve_required_fields(self, feature_layer, field_labels):
        fields = arcpy.ListFields(feature_layer)
        resolved = {}
        missing = []
        duplicated = []

        for label in field_labels:
            target = self._normalize_text(label)
            matches = []
            seen_names = set()
            for field in fields:
                field_name = getattr(field, "name", "")
                alias_name = getattr(field, "aliasName", "")
                if (
                    self._normalize_text(field_name) == target
                    or self._normalize_text(alias_name) == target
                ):
                    if field_name not in seen_names:
                        matches.append(field)
                        seen_names.add(field_name)

            if not matches:
                missing.append(label)
            elif len(matches) > 1:
                duplicated.append(
                    "{0}: {1}".format(
                        label,
                        "、".join([getattr(field, "name", "") for field in matches]),
                    )
                )
            else:
                resolved[label] = getattr(matches[0], "name", label)

        if missing:
            raise arcpy.ExecuteError(
                "输入图层缺少必要字段或字段别名: {0}".format("、".join(missing))
            )
        if duplicated:
            raise arcpy.ExecuteError(
                "输入图层存在重复字段名/别名，无法确定唯一字段: {0}".format("；".join(duplicated))
            )

        return resolved

    def _get_source_dataset(self, feature_desc):
        catalog_path = getattr(feature_desc, "catalogPath", None)
        if catalog_path:
            return catalog_path

        data_element = getattr(feature_desc, "dataElement", None)
        if data_element and getattr(data_element, "catalogPath", None):
            return data_element.catalogPath

        raise arcpy.ExecuteError("无法识别输入图层的数据源路径。")

    def _create_merged_group_feature_class(self, group_records, feature_desc):
        scratch_workspace = arcpy.env.scratchGDB or arcpy.env.scratchFolder or os.getcwd()
        if not arcpy.Exists(scratch_workspace) and not os.path.exists(scratch_workspace):
            os.makedirs(scratch_workspace)

        feature_class_name = arcpy.CreateUniqueName("codex_grouped_parcels", scratch_workspace)
        spatial_reference = getattr(feature_desc, "spatialReference", None)
        arcpy.management.CreateFeatureclass(
            os.path.dirname(feature_class_name),
            os.path.basename(feature_class_name),
            "POLYGON",
            spatial_reference=spatial_reference,
        )
        arcpy.management.AddField(feature_class_name, GROUP_ID_FIELD, "LONG")
        arcpy.management.AddField(feature_class_name, GROUP_NAME_FIELD, "TEXT", field_length=255)

        with arcpy.da.InsertCursor(
            feature_class_name,
            [GROUP_ID_FIELD, GROUP_NAME_FIELD, "SHAPE@"],
        ) as cursor:
            for group in group_records:
                cursor.insertRow(
                    [
                        group["group_id"],
                        self._format_text_value(group["name"]),
                        group["geometry"],
                    ]
                )

        return feature_class_name

    def _add_temp_merged_export_layer(self, target_map, merged_feature_class, symbol_name, messages):
        temp_name = "__CODEx_Export_{0}__".format(self._sanitize_filename(symbol_name))

        for lyr in target_map.listLayers():
            if lyr.name == temp_name:
                target_map.removeLayer(lyr)

        added = target_map.addDataFromPath(merged_feature_class)
        export_layer = added[0] if isinstance(added, list) else added
        export_layer.name = temp_name
        self._apply_gallery_symbol(export_layer, symbol_name, messages)

        all_layers = target_map.listLayers()
        if len(all_layers) > 1:
            for ref_layer in all_layers:
                if ref_layer.name != temp_name:
                    target_map.moveLayer(ref_layer, export_layer, "BEFORE")
                    break

        return export_layer

    def _add_temp_export_layer(self, target_map, source_dataset, source_layer, temp_layer_file, symbol_name, messages):
        temp_name = "__CODEx_Export_{0}__".format(self._sanitize_filename(symbol_name))

        for lyr in target_map.listLayers():
            if lyr.name == temp_name:
                target_map.removeLayer(lyr)

        try:
            arcpy.management.SaveToLayerFile(source_layer, temp_layer_file, "RELATIVE")
            layer_file = arcpy.mp.LayerFile(temp_layer_file)
            added = target_map.addLayer(layer_file)
            export_layer = added[0] if isinstance(added, list) else added
        except Exception:
            added = target_map.addDataFromPath(source_dataset)
            export_layer = added[0] if isinstance(added, list) else added

        export_layer.name = temp_name
        self._apply_gallery_symbol(export_layer, symbol_name, messages)

        all_layers = target_map.listLayers()
        if len(all_layers) > 1:
            for ref_layer in all_layers:
                if ref_layer.name != temp_name:
                    target_map.moveLayer(ref_layer, export_layer, "BEFORE")
                    break

        return export_layer

    def _add_temp_image_layer(self, target_map, parcel_layer, image_path, messages):
        temp_prefix = "__CODEx_Image_"
        for lyr in target_map.listLayers():
            if lyr.name.startswith(temp_prefix):
                target_map.removeLayer(lyr)

        added = target_map.addDataFromPath(image_path)
        image_layer = added[0] if isinstance(added, list) else added
        image_layer.name = "{0}{1}__".format(temp_prefix, self._sanitize_filename(os.path.basename(image_path)))
        self._make_raster_background_transparent(image_layer, messages)

        try:
            target_map.moveLayer(parcel_layer, image_layer, "AFTER")
        except Exception:
            pass

        return image_layer

    def _make_raster_background_transparent(self, image_layer, messages):
        applied = False

        try:
            sym = image_layer.symbology
            if hasattr(sym, "colorizer") and hasattr(sym.colorizer, "noDataColor"):
                sym.colorizer.noDataColor = {"RGB": [0, 0, 0, 0]}
                image_layer.symbology = sym
                applied = True
        except Exception:
            pass

        try:
            layer_cim = image_layer.getDefinition("V3")
            colorizer = getattr(layer_cim, "colorizer", None)
            if colorizer is None:
                return

            if hasattr(colorizer, "displayBackgroundValue"):
                colorizer.displayBackgroundValue = True

            if hasattr(colorizer, "backgroundValue"):
                colorizer.backgroundValue = 0
            for attr_name in (
                "backgroundValueRed",
                "backgroundValueGreen",
                "backgroundValueBlue",
                "backgroundValueCyan",
                "backgroundValueMagenta",
                "backgroundValueYellow",
                "backgroundValueBlack",
            ):
                if hasattr(colorizer, attr_name):
                    setattr(colorizer, attr_name, 0)

            if hasattr(colorizer, "backgroundColor"):
                colorizer.backgroundColor = self._transparent_cim_color(getattr(colorizer, "backgroundColor", None))
            if hasattr(colorizer, "noDataColor"):
                colorizer.noDataColor = self._transparent_cim_color(getattr(colorizer, "noDataColor", None))

            image_layer.setDefinition(layer_cim)
            applied = True
        except Exception:
            pass

        if not applied:
            self._add_warning(messages, "未能自动设置影像背景透明，影像可能仍显示黑边。")

    def _transparent_cim_color(self, color):
        if color is None:
            try:
                color = arcpy.cim.CreateCIMObjectFromClassName("CIMRGBColor", "V3")
            except Exception:
                return {"RGB": [0, 0, 0, 0]}

        if hasattr(color, "values"):
            color.values = [0, 0, 0, 0]
            return color

        if isinstance(color, dict):
            color["RGB"] = [0, 0, 0, 0]
            return color

        return {"RGB": [0, 0, 0, 0]}

    def _get_layer_extent(self, layer, data_path):
        try:
            extent = arcpy.Describe(layer).extent
        except Exception:
            extent = arcpy.Describe(data_path).extent

        if extent is None:
            raise arcpy.ExecuteError("无法获取影像范围: {0}".format(data_path))
        return extent

    def _build_temp_layer_file_path(self, layout_name):
        scratch_folder = arcpy.env.scratchFolder or os.environ.get("TEMP") or os.getcwd()
        if not os.path.exists(scratch_folder):
            os.makedirs(scratch_folder)

        safe_name = self._sanitize_filename(layout_name)
        return os.path.join(scratch_folder, "__codex_export_layer_{0}.lyrx".format(safe_name))

    def _apply_gallery_symbol(self, export_layer, symbol_name, messages):
        try:
            sym = export_layer.symbology
            if not hasattr(sym, "renderer"):
                return

            if getattr(sym.renderer, "type", "") != "SimpleRenderer":
                sym.updateRenderer("SimpleRenderer")

            if hasattr(sym.renderer, "symbol"):
                sym.renderer.symbol.applySymbolFromGallery(symbol_name)
                export_layer.symbology = sym
                messages.addMessage("已从收藏/样式库应用同名符号: {0}".format(symbol_name))
        except Exception:
            self._add_warning(messages, "未能从收藏/样式库应用同名符号，继续使用图层原有符号。")

    def _project_geometry_to_target(self, geom, target_sr):
        if geom is None or not target_sr:
            return geom

        geom_sr = getattr(geom, "spatialReference", None)
        if not geom_sr:
            return geom

        target_name = self._normalize_text(getattr(target_sr, "name", ""))
        geom_name = self._normalize_text(getattr(geom_sr, "name", ""))
        if target_name in ("", "unknown") or geom_name in ("", "unknown"):
            return geom

        geom_code = getattr(geom_sr, "factoryCode", None)
        target_code = getattr(target_sr, "factoryCode", None)
        if geom_code not in (None, 0) and target_code not in (None, 0) and geom_code == target_code:
            return geom
        if geom_name == target_name:
            return geom

        return geom.projectAs(target_sr)

    def _get_feature_anchor_point(self, geom, target_sr):
        target_geom = self._project_geometry_to_target(geom, target_sr)
        if target_geom is None:
            return None

        anchor_point = getattr(target_geom, "centroid", None)
        if anchor_point is None:
            anchor_point = getattr(target_geom, "labelPoint", None)

        return anchor_point

    def _map_point_to_layout_point(self, map_frame, map_point, messages):
        if map_point is None:
            self._add_warning(messages, "无法计算图斑中心点，跳过牵引线更新。")
            return None

        if self._map_frame_is_rotated(map_frame):
            self._add_warning(messages, "2024年现状图地图框存在旋转，跳过牵引线更新以避免位置错误。")
            return None

        try:
            map_frame.setAnchor("BOTTOM_LEFT_CORNER")
        except Exception:
            pass

        try:
            extent = map_frame.camera.getExtent()
            extent_width = float(extent.XMax - extent.XMin)
            extent_height = float(extent.YMax - extent.YMin)
            if extent_width == 0 or extent_height == 0:
                self._add_warning(messages, "地图框范围无效，跳过牵引线更新。")
                return None

            x_ratio = (float(map_point.X) - float(extent.XMin)) / extent_width
            y_ratio = (float(map_point.Y) - float(extent.YMin)) / extent_height
            page_x = float(map_frame.elementPositionX) + x_ratio * float(map_frame.elementWidth)
            page_y = float(map_frame.elementPositionY) + y_ratio * float(map_frame.elementHeight)
            return arcpy.Point(page_x, page_y)
        except Exception as exc:
            self._add_warning(messages, "计算图斑中心页面位置失败，跳过牵引线更新: {0}".format(str(exc)))
            return None

    def _map_frame_is_rotated(self, map_frame):
        for attr_name in ("elementRotation",):
            try:
                if abs(float(getattr(map_frame, attr_name, 0) or 0)) > 0.000001:
                    return True
            except Exception:
                pass

        for attr_name in ("heading", "rotation"):
            try:
                if abs(float(getattr(map_frame.camera, attr_name, 0) or 0)) > 0.000001:
                    return True
            except Exception:
                pass

        return False

    def _get_feature_layout_radius(self, geom, target_sr, map_frame, center_point, messages):
        target_geom = self._project_geometry_to_target(geom, target_sr)
        if target_geom is None or center_point is None:
            return 0.0

        layout_points = []
        for map_point in self._iter_geometry_points(target_geom):
            layout_point = self._map_point_to_layout_point(map_frame, map_point, messages)
            if layout_point is not None:
                layout_points.append(layout_point)

        if not layout_points:
            try:
                extent = target_geom.extent
                corners = [
                    arcpy.Point(extent.XMin, extent.YMin),
                    arcpy.Point(extent.XMin, extent.YMax),
                    arcpy.Point(extent.XMax, extent.YMin),
                    arcpy.Point(extent.XMax, extent.YMax),
                ]
                for map_point in corners:
                    layout_point = self._map_point_to_layout_point(map_frame, map_point, messages)
                    if layout_point is not None:
                        layout_points.append(layout_point)
            except Exception:
                pass

        radius = 0.0
        for layout_point in layout_points:
            dx = float(layout_point.X) - float(center_point.X)
            dy = float(layout_point.Y) - float(center_point.Y)
            radius = max(radius, (dx * dx + dy * dy) ** 0.5)
        return radius

    def _iter_geometry_points(self, geometry):
        if geometry is None:
            return

        try:
            for part in geometry:
                for point in part:
                    if point is None:
                        continue
                    if hasattr(point, "X") and hasattr(point, "Y"):
                        yield point
                    else:
                        try:
                            for nested_point in point:
                                if nested_point is not None and hasattr(nested_point, "X") and hasattr(nested_point, "Y"):
                                    yield nested_point
                        except Exception:
                            pass
        except Exception:
            try:
                point = getattr(geometry, "centroid", None)
                if point is not None:
                    yield point
            except Exception:
                return

    def _position_text_around_feature(
        self,
        context,
        parcel_layout_point,
        parcel_radius,
        clearance_cm,
        margin_cm,
        messages,
    ):
        text_element = context["text_element"]
        text_position = self._choose_text_position(
            context,
            parcel_layout_point,
            parcel_radius,
            clearance_cm,
            margin_cm,
            messages,
        )
        if text_position is None:
            return

        self._set_element_lower_left(text_element, text_position[0], text_position[1])

    def _sync_background_text_to_foreground(self, context):
        background_text = context.get("background_text_element")
        if background_text is None:
            return

        foreground_center = self._get_text_center_point(context["text_element"])
        self._set_element_center_point(background_text, foreground_center)

    def _choose_text_position(
        self,
        context,
        parcel_layout_point,
        parcel_radius,
        clearance_cm,
        margin_cm,
        messages,
    ):
        bounds = self._get_layout_page_bounds(context["layout"], margin_cm, messages)
        if bounds is None:
            return None

        min_x, min_y, max_x, max_y = bounds
        text_element = context["text_element"]
        text_width = max(float(getattr(text_element, "elementWidth", 0) or 0), 0.001)
        text_height = max(float(getattr(text_element, "elementHeight", 0) or 0), 0.001)
        clearance = self._centimeters_to_layout_units(context["layout"], clearance_cm)
        page_center = arcpy.Point((min_x + max_x) / 2.0, (min_y + max_y) / 2.0)
        preferred = self._normalize_vector(
            float(page_center.X) - float(parcel_layout_point.X),
            float(page_center.Y) - float(parcel_layout_point.Y),
        )

        directions = [preferred]
        eight_directions = [
            (1.0, 0.0),
            (1.0, 1.0),
            (0.0, 1.0),
            (-1.0, 1.0),
            (-1.0, 0.0),
            (-1.0, -1.0),
            (0.0, -1.0),
            (1.0, -1.0),
        ]
        eight_directions = [self._normalize_vector(dx, dy) for dx, dy in eight_directions]
        eight_directions.sort(key=lambda item: item[0] * preferred[0] + item[1] * preferred[1], reverse=True)
        for direction in eight_directions:
            if not self._same_direction(direction, preferred):
                directions.append(direction)

        first_left = None
        first_bottom = None
        for direction in directions:
            left, bottom = self._text_lower_left_for_direction(
                parcel_layout_point,
                direction,
                float(parcel_radius),
                clearance,
                text_width,
                text_height,
            )
            if first_left is None:
                first_left = left
                first_bottom = bottom
            if self._text_fits_bounds(left, bottom, text_width, text_height, bounds):
                return left, bottom

        self._add_warning(messages, "未找到完全满足避让和页面边界的气泡位置，已将气泡夹回页面范围内。")
        return self._clamp_text_position(first_left, first_bottom, text_width, text_height, bounds)

    def _get_layout_page_bounds(self, layout, margin_cm, messages):
        try:
            page_width = float(getattr(layout, "pageWidth", 0) or 0)
            page_height = float(getattr(layout, "pageHeight", 0) or 0)
        except Exception:
            page_width = 0.0
            page_height = 0.0

        if page_width <= 0 or page_height <= 0:
            self._add_warning(messages, "无法获取布局页面尺寸，已跳过气泡自动摆放。")
            return None

        margin = self._centimeters_to_layout_units(layout, margin_cm)
        if margin * 2.0 >= page_width or margin * 2.0 >= page_height:
            self._add_warning(messages, "气泡页面留边过大，已按 0 留边处理。")
            margin = 0.0

        return margin, margin, page_width - margin, page_height - margin

    def _text_lower_left_for_direction(
        self,
        parcel_layout_point,
        direction,
        parcel_radius,
        clearance,
        text_width,
        text_height,
    ):
        dx, dy = direction
        half_projection = abs(dx) * text_width / 2.0 + abs(dy) * text_height / 2.0
        distance = parcel_radius + clearance + half_projection
        center_x = float(parcel_layout_point.X) + dx * distance
        center_y = float(parcel_layout_point.Y) + dy * distance
        return center_x - text_width / 2.0, center_y - text_height / 2.0

    def _text_fits_bounds(self, left, bottom, width, height, bounds):
        min_x, min_y, max_x, max_y = bounds
        return left >= min_x and bottom >= min_y and left + width <= max_x and bottom + height <= max_y

    def _clamp_text_position(self, left, bottom, width, height, bounds):
        min_x, min_y, max_x, max_y = bounds
        if max_x - min_x <= width:
            clamped_left = min_x
        else:
            clamped_left = min(max(left, min_x), max_x - width)

        if max_y - min_y <= height:
            clamped_bottom = min_y
        else:
            clamped_bottom = min(max(bottom, min_y), max_y - height)

        return clamped_left, clamped_bottom

    def _normalize_vector(self, dx, dy):
        length = (dx * dx + dy * dy) ** 0.5
        if length == 0:
            return 0.0, 1.0
        return dx / length, dy / length

    def _same_direction(self, first, second):
        return abs(first[0] - second[0]) < 0.000001 and abs(first[1] - second[1]) < 0.000001

    def _update_leader_wedge(self, context, parcel_layout_point, wedge_width_cm, messages):
        leader_wedge = context.get("leader_wedge_element")
        if leader_wedge is None:
            self._add_warning(messages, "未找到动态标志牵引角，已跳过牵引角更新。")
            return

        try:
            text_point = self._get_text_center_point(context["text_element"])
            wedge_width = self._centimeters_to_layout_units(context["layout"], wedge_width_cm)
            base_left, tip, base_right = self._build_leader_wedge_points(
                text_point,
                parcel_layout_point,
                wedge_width,
            )
            if not self._set_graphic_polygon_geometry(leader_wedge, [base_left, tip, base_right]):
                self._set_graphic_polygon_bounds(leader_wedge, [base_left, tip, base_right])
                self._add_warning(messages, "未能直接写入牵引角几何，已用图形元素边界近似更新。")
        except Exception as exc:
            self._add_warning(messages, "更新动态标志牵引角失败，已继续出图: {0}".format(str(exc)))

    def _get_text_center_point(self, text_element):
        left, bottom = self._get_element_lower_left(text_element)
        width = float(getattr(text_element, "elementWidth", 0) or 0)
        height = float(getattr(text_element, "elementHeight", 0) or 0)
        return arcpy.Point(left + width / 2.0, bottom + height / 2.0)

    def _build_leader_wedge_points(self, base_center, tip_point, base_width):
        dx = float(tip_point.X) - float(base_center.X)
        dy = float(tip_point.Y) - float(base_center.Y)
        length = (dx * dx + dy * dy) ** 0.5
        if length == 0:
            length = 1.0
            dx = 0.0
            dy = 1.0

        unit_perp_x = -dy / length
        unit_perp_y = dx / length
        half_width = float(base_width) / 2.0

        base_left = arcpy.Point(
            float(base_center.X) + unit_perp_x * half_width,
            float(base_center.Y) + unit_perp_y * half_width,
        )
        base_right = arcpy.Point(
            float(base_center.X) - unit_perp_x * half_width,
            float(base_center.Y) - unit_perp_y * half_width,
        )
        return base_left, tip_point, base_right

    def _get_element_lower_left(self, element):
        x = float(element.elementPositionX)
        y = float(element.elementPositionY)
        width = float(getattr(element, "elementWidth", 0) or 0)
        height = float(getattr(element, "elementHeight", 0) or 0)
        anchor = self._normalize_text(getattr(element, "anchor", ""))

        if "right" in anchor:
            x -= width
        elif "center" in anchor or "centre" in anchor:
            x -= width / 2.0

        if "top" in anchor:
            y -= height
        elif "center" in anchor or "centre" in anchor:
            y -= height / 2.0

        return x, y

    def _set_element_lower_left(self, element, left, bottom):
        width = float(getattr(element, "elementWidth", 0) or 0)
        height = float(getattr(element, "elementHeight", 0) or 0)
        anchor = self._normalize_text(getattr(element, "anchor", ""))

        x = float(left)
        y = float(bottom)

        if "right" in anchor:
            x += width
        elif "center" in anchor or "centre" in anchor:
            x += width / 2.0

        if "top" in anchor:
            y += height
        elif "center" in anchor or "centre" in anchor:
            y += height / 2.0

        element.elementPositionX = x
        element.elementPositionY = y

    def _set_element_center_point(self, element, center_point):
        width = float(getattr(element, "elementWidth", 0) or 0)
        height = float(getattr(element, "elementHeight", 0) or 0)
        left = float(center_point.X) - width / 2.0
        bottom = float(center_point.Y) - height / 2.0
        self._set_element_lower_left(element, left, bottom)

    def _set_graphic_polygon_geometry(self, graphic_element, points):
        polygon_points = list(points) + [points[0]]
        polygon_geometry = arcpy.Polygon(arcpy.Array(polygon_points))
        element_cim = graphic_element.getDefinition("V3")
        graphic = getattr(element_cim, "graphic", None)
        if graphic is None:
            return False

        for attr_name in ("geometry", "polygon", "shape"):
            if hasattr(graphic, attr_name):
                try:
                    setattr(graphic, attr_name, polygon_geometry)
                    graphic_element.setDefinition(element_cim)
                    return True
                except Exception:
                    pass

        return False

    def _set_graphic_polygon_bounds(self, graphic_element, points):
        x_values = [float(point.X) for point in points]
        y_values = [float(point.Y) for point in points]
        min_x = min(x_values)
        min_y = min(y_values)
        width = max(x_values) - min_x
        height = max(y_values) - min_y

        try:
            graphic_element.setAnchor("BOTTOM_LEFT_CORNER")
        except Exception:
            pass

        graphic_element.elementPositionX = min_x
        graphic_element.elementPositionY = min_y
        graphic_element.elementWidth = width if width > 0 else 0.001
        graphic_element.elementHeight = height if height > 0 else 0.001

    def _reset_text_callout_anchor(self, context, layout_point, offset_cm, messages):
        text_element = context["text_element"]
        original_x = context["original_text_x"]
        original_y = context["original_text_y"]

        try:
            text_element.setAnchor("BOTTOM_LEFT_CORNER")
        except Exception:
            pass

        try:
            offset_units = self._centimeters_to_layout_units(context["layout"], offset_cm)
            self._set_text_callout_enabled(text_element, False, messages, warn_if_missing=False)

            text_element.elementPositionX = layout_point.X
            text_element.elementPositionY = layout_point.Y + offset_units

            enabled = self._set_text_callout_enabled(text_element, True, messages, warn_if_missing=True)
            text_element.elementPositionX = original_x
            text_element.elementPositionY = original_y

            if not enabled:
                self._add_warning(messages, "未能重新开启动态标志文本牵引线，文本仍会导出。")
        except Exception as exc:
            try:
                text_element.elementPositionX = original_x
                text_element.elementPositionY = original_y
            except Exception:
                pass
            self._add_warning(messages, "重置动态标志文本牵引线锚点失败，已继续出图: {0}".format(str(exc)))

    def _set_text_callout_enabled(self, text_element, enabled, messages, warn_if_missing=True):
        try:
            text_cim = text_element.getDefinition("V3")
            callouts = []
            self._collect_callout_objects(text_cim, callouts, set())

            updated = False
            for callout in callouts:
                if self._set_callout_enabled_attributes(callout, enabled, set()):
                    updated = True

            if updated:
                text_element.setDefinition(text_cim)
            elif warn_if_missing:
                self._add_warning(messages, "未找到动态标志文本可写的牵引线开关。")

            return updated
        except Exception as exc:
            if warn_if_missing:
                self._add_warning(messages, "设置动态标志文本牵引线开关失败: {0}".format(str(exc)))
            return False

    def _set_callout_enabled_attributes(self, obj, enabled, visited):
        if obj is None or isinstance(obj, (str, int, float)):
            return False

        obj_id = id(obj)
        if obj_id in visited:
            return False
        visited.add(obj_id)

        updated = False
        if isinstance(obj, list):
            for item in obj:
                if self._set_callout_enabled_attributes(item, enabled, visited):
                    updated = True
            return updated

        if isinstance(obj, tuple):
            return False

        if isinstance(obj, dict):
            for key, value in obj.items():
                if self._is_callout_enabled_attr(key) and isinstance(value, bool):
                    obj[key] = enabled
                    updated = True
                elif self._set_callout_enabled_attributes(value, enabled, visited):
                    updated = True
            return updated

        if isinstance(obj, bool):
            return False

        for attr_name in self._iter_public_attrs(obj):
            try:
                value = getattr(obj, attr_name)
            except Exception:
                continue

            if self._is_callout_enabled_attr(attr_name) and isinstance(value, bool):
                try:
                    setattr(obj, attr_name, enabled)
                    updated = True
                    continue
                except Exception:
                    pass

            if self._set_callout_enabled_attributes(value, enabled, visited):
                updated = True

        return updated

    def _is_callout_enabled_attr(self, attr_name):
        name = self._normalize_text(attr_name)
        action_words = ("visible", "enabled", "show", "use", "draw", "display")
        if "leader" in name and any(word in name for word in action_words):
            return True
        if "callout" in name and any(word in name for word in action_words):
            return True
        if name in ("showleader", "showleaderline", "leaderlinevisible", "useleaderline"):
            return True
        return False

    def _update_text_callout_leader(self, text_element, layout_point, messages):
        try:
            text_cim = text_element.getDefinition("V3")
            updated = self._update_callout_object_points(text_cim, layout_point.X, layout_point.Y)
            if updated:
                text_element.setDefinition(text_cim)
            else:
                self._add_warning(messages, "未找到动态标志文本可写的牵引线锚点，已跳过牵引线更新。")
        except Exception as exc:
            self._add_warning(messages, "更新动态标志文本牵引线失败，已继续出图: {0}".format(str(exc)))

    def _update_callout_object_points(self, obj, x, y):
        visited = set()
        callouts = []
        self._collect_callout_objects(obj, callouts, visited)

        updated = False
        for callout in callouts:
            if self._update_leader_point_attributes(callout, x, y, set()):
                updated = True

        return updated

    def _collect_callout_objects(self, obj, callouts, visited):
        if obj is None or isinstance(obj, (str, int, float, bool)):
            return

        obj_id = id(obj)
        if obj_id in visited:
            return
        visited.add(obj_id)

        if isinstance(obj, (list, tuple)):
            for item in obj:
                self._collect_callout_objects(item, callouts, visited)
            return

        if isinstance(obj, dict):
            for key, value in obj.items():
                if "callout" in self._normalize_text(key):
                    callouts.append(value)
                self._collect_callout_objects(value, callouts, visited)
            return

        class_name = obj.__class__.__name__
        if "callout" in self._normalize_text(class_name):
            callouts.append(obj)

        for attr_name in self._iter_public_attrs(obj):
            try:
                value = getattr(obj, attr_name)
            except Exception:
                continue

            if "callout" in self._normalize_text(attr_name):
                callouts.append(value)
            self._collect_callout_objects(value, callouts, visited)

    def _update_leader_point_attributes(self, obj, x, y, visited):
        if obj is None or isinstance(obj, (str, int, float, bool)):
            return False

        obj_id = id(obj)
        if obj_id in visited:
            return False
        visited.add(obj_id)

        updated = False
        if isinstance(obj, list):
            for item in obj:
                if self._update_leader_point_attributes(item, x, y, visited):
                    updated = True
            return updated

        if isinstance(obj, tuple):
            return False

        if isinstance(obj, dict):
            for key, value in obj.items():
                if self._is_leader_point_attr(key) and self._is_point_like(value):
                    obj[key] = self._set_point_like(value, x, y)
                    updated = True
                elif self._update_leader_point_attributes(value, x, y, visited):
                    updated = True
            return updated

        for attr_name in self._iter_public_attrs(obj):
            try:
                value = getattr(obj, attr_name)
            except Exception:
                continue

            if self._is_leader_point_attr(attr_name) and self._is_point_like(value):
                try:
                    setattr(obj, attr_name, self._set_point_like(value, x, y))
                    updated = True
                    continue
                except Exception:
                    pass

            if self._update_leader_point_attributes(value, x, y, visited):
                updated = True

        return updated

    def _is_leader_point_attr(self, attr_name):
        name = self._normalize_text(attr_name)
        if "leader" in name and ("point" in name or "anchor" in name or "location" in name):
            return True
        if "callout" in name and ("point" in name or "anchor" in name):
            return True
        if name in ("anchorpoint", "leaderanchor", "leaderlineanchorpoint"):
            return True
        return False

    def _is_point_like(self, value):
        if value is None:
            return False
        if isinstance(value, dict):
            return True
        if isinstance(value, (list, tuple)):
            return len(value) >= 2
        return (
            (hasattr(value, "X") and hasattr(value, "Y"))
            or (hasattr(value, "x") and hasattr(value, "y"))
        )

    def _set_point_like(self, value, x, y):
        if value is None:
            return arcpy.Point(x, y)

        if isinstance(value, dict):
            if "X" in value or "Y" in value:
                value["X"] = x
                value["Y"] = y
            else:
                value["x"] = x
                value["y"] = y
            return value

        if isinstance(value, list):
            value[0] = x
            value[1] = y
            return value

        if hasattr(value, "X") and hasattr(value, "Y"):
            value.X = x
            value.Y = y
            return value

        if hasattr(value, "x") and hasattr(value, "y"):
            value.x = x
            value.y = y
            return value

        return arcpy.Point(x, y)

    def _iter_public_attrs(self, obj):
        for attr_name in dir(obj):
            if attr_name.startswith("_"):
                continue
            try:
                value = getattr(obj, attr_name)
            except Exception:
                continue
            if callable(value):
                continue
            yield attr_name

    def _add_warning(self, messages, text):
        try:
            arcpy.AddWarning(text)
            return
        except Exception:
            pass

        try:
            messages.addWarningMessage(text)
            return
        except Exception:
            pass

        try:
            messages.addMessage("警告: {0}".format(text))
        except Exception:
            pass

    def _project_extent_to_target(self, extent, target_sr):
        if extent is None or not target_sr:
            return extent

        extent_sr = getattr(extent, "spatialReference", None)
        if not extent_sr:
            return extent

        target_name = self._normalize_text(getattr(target_sr, "name", ""))
        extent_name = self._normalize_text(getattr(extent_sr, "name", ""))
        if target_name in ("", "unknown") or extent_name in ("", "unknown"):
            return extent

        extent_code = getattr(extent_sr, "factoryCode", None)
        target_code = getattr(target_sr, "factoryCode", None)
        if extent_code not in (None, 0) and target_code not in (None, 0) and extent_code == target_code:
            return extent
        if extent_name == target_name:
            return extent

        return extent.projectAs(target_sr)

    def _remove_temp_export_layer(self, target_map, export_layer):
        try:
            target_map.removeLayer(export_layer)
        except Exception:
            pass

    def _sanitize_filename(self, value):
        text = u"{0}".format(value).strip()
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            text = text.replace(char, "_")
        return text.rstrip(".") or "未命名图件"

    def _is_empty_geometry(self, geom):
        try:
            return int(getattr(geom, "pointCount", 0)) == 0 or int(getattr(geom, "partCount", 0)) == 0
        except Exception:
            return False

    def _normalize_text(self, value):
        return u"{0}".format(value).strip().lower()

    def _normalize_sheet_key(self, value):
        text = self._normalize_text(value)
        stem, ext = os.path.splitext(text)
        if ext.lower() in IMAGE_EXTENSIONS:
            return stem
        return text

    def _text_value_is_empty(self, value):
        if value is None:
            return True
        return u"{0}".format(value).strip() == ""

    def _format_text_value(self, value):
        return u"{0}".format(value).strip()

    def _as_bool(self, value_text):
        return u"{0}".format(value_text).lower() == "true"

    def _parameter_as_bool(self, parameter, default=False):
        value_text = getattr(parameter, "valueAsText", None)
        if value_text not in (None, ""):
            return self._as_bool(value_text)

        value = getattr(parameter, "value", None)
        if value in (None, ""):
            return default
        return self._as_bool(value)

    def _parameter_as_float(self, parameter, default=0.0):
        value_text = getattr(parameter, "valueAsText", None)
        if value_text in (None, ""):
            value_text = getattr(parameter, "value", None)

        if value_text in (None, ""):
            return float(default)

        try:
            return float(value_text)
        except Exception:
            raise arcpy.ExecuteError("参数 {0} 必须是数字。".format(parameter.displayName))
