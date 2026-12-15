import flet as ft
import requests

AREA_URL = "http://www.jma.go.jp/bosai/common/const/area.json"
FORECAST_URL = "https://www.jma.go.jp/bosai/forecast/data/forecast/{area_code}.json"

HEADER_BG = ft.Colors.INDIGO_800
SIDEBAR_BG = ft.Colors.BLUE_GREY_700
MAIN_BG = ft.Colors.BLUE_GREY_200
CARD_BG = ft.Colors.WHITE


def weather_to_visual(weather_text: str):
    """Return (icon, color) based on JMA weather text."""
    text = weather_text or ""
    if "雪" in text:
        return ft.Icons.AC_UNIT, ft.Colors.LIGHT_BLUE_400
    if "雨" in text or "雷" in text:
        return ft.Icons.UMBRELLA, ft.Colors.BLUE_600
    if "晴" in text and "曇" in text:
        return ft.Icons.WB_SUNNY, ft.Colors.ORANGE_600
    if "晴" in text:
        return ft.Icons.WB_SUNNY, ft.Colors.ORANGE_500
    if "曇" in text:
        return ft.Icons.CLOUD, ft.Colors.GREY_500
    return ft.Icons.WB_CLOUDY, ft.Colors.BLUE_GREY_400


def fetch_areas() -> list[dict]:
    """Fetch regions (centers) and their child prefectures (offices) from JMA."""
    resp = requests.get(AREA_URL, timeout=10)
    resp.raise_for_status()
    data = resp.json()

    centers = data.get("centers", {})
    offices = data.get("offices", {})

    regions = []
    for center_code, center_info in centers.items():
        children = []
        for office_code in center_info.get("children", []):
            if office_code in offices:
                children.append({
                    "code": office_code,
                    "name": offices[office_code].get("name", office_code),
                })
        regions.append({
            "code": center_code,
            "name": center_info.get("name", center_code),
            "children": children,
        })
    return regions


def parse_weekly_forecast(area_code: str) -> list[dict]:
    """Parse daily dates, weather descriptions, and min/max temperatures from JMA JSON."""
    url = FORECAST_URL.format(area_code=area_code)
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    forecast_data = resp.json()

    if not forecast_data:
        return []

    short_series = forecast_data[0].get("timeSeries", [])
    weekly_series = forecast_data[1].get("timeSeries", []) if len(forecast_data) > 1 else []

    daily_map: dict[str, dict] = {}

    def ensure_day(date_str: str):
        day_key = date_str[:10]
        if day_key not in daily_map:
            daily_map[day_key] = {
                "date": day_key,
                "weather": "",
                "min_temp": "",
                "max_temp": "",
            }
        return daily_map[day_key]

    if weekly_series:
        w_times = weekly_series[0].get("timeDefines", [])
        w_areas = weekly_series[0].get("areas", [])
        weathers = w_areas[0].get("weathers", []) if w_areas else []
        for idx, t in enumerate(w_times):
            entry = ensure_day(t)
            if idx < len(weathers) and weathers[idx]:
                entry["weather"] = weathers[idx].replace(" ", " ")

        if len(weekly_series) > 1:
            t_times = weekly_series[1].get("timeDefines", [])
            t_areas = weekly_series[1].get("areas", [])
            temps_min = t_areas[0].get("tempsMin", []) if t_areas else []
            temps_max = t_areas[0].get("tempsMax", []) if t_areas else []
            for idx, t in enumerate(t_times):
                entry = ensure_day(t)
                if idx < len(temps_min) and temps_min[idx] != "":
                    entry["min_temp"] = temps_min[idx]
                if idx < len(temps_max) and temps_max[idx] != "":
                    entry["max_temp"] = temps_max[idx]

    if short_series:
        s_times = short_series[0].get("timeDefines", [])
        s_areas = short_series[0].get("areas", [])
        s_weathers = s_areas[0].get("weathers", []) if s_areas else []
        for idx, t in enumerate(s_times):
            entry = ensure_day(t)
            if idx < len(s_weathers) and s_weathers[idx]:
                entry["weather"] = s_weathers[idx].replace(" ", " ")

        for ts in short_series[1:]:
            areas = ts.get("areas", [])
            if not areas:
                continue
            area0 = areas[0]
            if "temps" in area0:
                t_times = ts.get("timeDefines", [])
                temps = area0.get("temps", [])
                for idx, t in enumerate(t_times):
                    if idx < len(temps) and temps[idx] != "":
                        entry = ensure_day(t)
                        val = temps[idx]
                        if not entry["min_temp"]:
                            entry["min_temp"] = val
                        elif not entry["max_temp"]:
                            entry["max_temp"] = val

    sorted_days = [daily_map[k] for k in sorted(daily_map.keys())]
    return sorted_days[:7]


def main(page: ft.Page):
    page.title = "天気予報アプリ"
    page.window.width = 1240
    page.window.height = 760
    page.window.min_width = 840
    page.window.min_height = 540
    page.padding = 0
    page.bgcolor = MAIN_BG
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.INDIGO, use_material3=True)

    header = ft.Container(
        bgcolor=HEADER_BG,
        padding=ft.Padding.symmetric(vertical=14, horizontal=20),
        content=ft.Row(
            [
                ft.Icon(ft.Icons.WB_SUNNY_OUTLINED, color=ft.Colors.WHITE, size=26),
                ft.Text(
                    "天気予報",
                    size=22,
                    color=ft.Colors.WHITE,
                    weight=ft.FontWeight.W_500,
                    expand=True,
                ),
                ft.Icon(ft.Icons.MORE_HORIZ, color=ft.Colors.WHITE_70, size=24),
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=18,
        ),
    )

    forecast_grid = ft.ResponsiveRow(
        controls=[],
        spacing=16,
        run_spacing=16,
    )

    status_text = ft.Text("", color=ft.Colors.BLUE_GREY_900, size=14)

    main_section = ft.Container(
        bgcolor=MAIN_BG,
        padding=24,
        expand=True,
        content=ft.Column(
            [
                ft.Container(
                    content=ft.Icon(ft.Icons.ARROW_BACK, size=16, color=ft.Colors.BLUE_GREY_700),
                    bgcolor=ft.Colors.BLUE_GREY_300,
                    padding=6,
                    border_radius=20,
                    width=28,
                    height=28,
                ),
                status_text,
                forecast_grid,
            ],
            spacing=14,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        ),
    )

    sidebar_items: list[ft.Control] = [
        ft.Container(
            padding=ft.Padding.symmetric(horizontal=16, vertical=14),
            content=ft.Row(
                [
                    ft.Text("地域を選択", size=14, color=ft.Colors.WHITE, weight=ft.FontWeight.W_500),
                    ft.Icon(ft.Icons.KEYBOARD_ARROW_DOWN, color=ft.Colors.WHITE_70, size=18),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
        ),
        ft.Divider(height=1, color=ft.Colors.WHITE_24),
    ]

    def build_forecast_card(day: dict) -> ft.Control:
        icon, icon_color = weather_to_visual(day["weather"])
        min_str = f"{day['min_temp']}°C" if day["min_temp"] != "" else "°C"
        max_str = f"{day['max_temp']}°C" if day["max_temp"] != "" else "°C"

        return ft.Container(
            col={"xs": 12, "sm": 6, "md": 4, "lg": 3},
            bgcolor=CARD_BG,
            border_radius=12,
            padding=ft.Padding.symmetric(vertical=20, horizontal=14),
            shadow=ft.BoxShadow(
                spread_radius=0,
                blur_radius=4,
                color=ft.Colors.with_opacity(0.08, ft.Colors.BLACK),
                offset=ft.Offset(0, 2),
            ),
            content=ft.Column(
                [
                    ft.Text(
                        day["date"],
                        size=14,
                        color=ft.Colors.BLACK_87,
                        weight=ft.FontWeight.W_500,
                    ),
                    ft.Icon(icon, size=56, color=icon_color),
                    ft.Text(
                        day["weather"] or "情報なし",
                        size=13,
                        color=ft.Colors.BLACK_87,
                        text_align=ft.TextAlign.CENTER,
                        max_lines=2,
                    ),
                    ft.Row(
                        [
                            ft.Text(min_str, size=13, color=ft.Colors.BLUE_600, weight=ft.FontWeight.W_500),
                            ft.Text("/", size=13, color=ft.Colors.GREY_500),
                            ft.Text(max_str, size=13, color=ft.Colors.RED_600, weight=ft.FontWeight.W_500),
                        ],
                        alignment=ft.MainAxisAlignment.CENTER,
                        spacing=6,
                    ),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                spacing=12,
            ),
        )

    def select_area(area_code: str, area_name: str):
        status_text.value = f"{area_name}（{area_code}）の天気予報"
        forecast_grid.controls.clear()
        try:
            days = parse_weekly_forecast(area_code)
            if not days:
                forecast_grid.controls.append(
                    ft.Text("天気データを取得できませんでした。", color=ft.Colors.RED_700)
                )
            else:
                for d in days:
                    forecast_grid.controls.append(build_forecast_card(d))
        except Exception as e:
            forecast_grid.controls.append(
                ft.Text(f"取得エラー: {e}", color=ft.Colors.RED_700)
            )
        page.update()

    try:
        regions = fetch_areas()
        for region in regions:
            pref_tiles = []
            for child in region["children"]:
                code = child["code"]
                name = child["name"]
                pref_tiles.append(
                    ft.ListTile(
                        title=ft.Text(name, size=13, color=ft.Colors.WHITE),
                        subtitle=ft.Text(code, size=11, color=ft.Colors.WHITE_70),
                        dense=True,
                        on_click=lambda e, c=code, n=name: select_area(c, n),
                    )
                )

            sidebar_items.append(
                ft.ExpansionTile(
                    title=ft.Text(region["name"], size=13, color=ft.Colors.WHITE),
                    subtitle=ft.Text(region["code"], size=11, color=ft.Colors.WHITE_70),
                    icon_color=ft.Colors.WHITE_70,
                    collapsed_icon_color=ft.Colors.WHITE_70,
                    text_color=ft.Colors.WHITE,
                    collapsed_text_color=ft.Colors.WHITE,
                    controls=pref_tiles,
                )
            )
    except Exception as e:
        sidebar_items.append(
            ft.Container(
                padding=16,
                content=ft.Text(f"地域リスト取得失敗: {e}", color=ft.Colors.AMBER_200, size=12),
            )
        )

    sidebar = ft.Container(
        bgcolor=SIDEBAR_BG,
        expand=True,
        content=ft.Column(
            sidebar_items,
            spacing=0,
            scroll=ft.ScrollMode.AUTO,
        ),
    )

    content = ft.ResponsiveRow(
        [
            ft.Container(sidebar, col={"xs": 12, "md": 4, "lg": 3}, padding=0),
            ft.Container(main_section, col={"xs": 12, "md": 8, "lg": 9}, padding=0),
        ],
        spacing=0,
        run_spacing=0,
        expand=True,
    )

    body_container = ft.Container(content=content, expand=True)

    page.add(
        ft.Column(
            [
                header,
                body_container,
            ],
            expand=True,
            spacing=0,
        )
    )

    select_area("130000", "東京都")


if __name__ == "__main__":
    ft.run(main)