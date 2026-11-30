"""Render the v1 offline course directory from release-owned sources."""
from html import escape
import json
from string import Template
from urllib.parse import quote


COURSE_ENTRY = 'index.html'
COURSE_CATALOG = 'validation/tutorial-course/catalog.json'
COURSE_TEMPLATE = 'validation/tutorial-course/player.html'
COURSE_SOURCES = (COURSE_CATALOG, COURSE_TEMPLATE)
COURSE_GROUPS = (
    ('QCBlender 安装与入门', tuple(f'B{number:02}' for number in range(1, 5))),
    ('科研作图', tuple(f'A{number:02}' for number in range(1, 9))),
    ('专题', tuple(f'S{number:02}' for number in range(1, 7))),
)
MEDIA_EPISODES = frozenset(episode for _, episodes in COURSE_GROUPS for episode in episodes)
MEDIA_PREFIX = 'media/tutorial-series-v1/'


def link(path, label, attributes=''):
    return f'<a href="{quote(path, safe="/")}"{attributes}>{escape(label)}</a>'


def render_course(read, media, materials, version):
    catalog = json.loads(read(COURSE_CATALOG))
    lessons = catalog['lessons']
    if catalog['schema'] != 'qcblender.tutorial-course.v1' or set(lessons) != MEDIA_EPISODES:
        raise ValueError('Tutorial course catalog must list all 18 known episodes')
    sections = []
    first_video = first_label = ''
    for group, episodes in COURSE_GROUPS:
        rows = []
        for episode in episodes:
            folder = MEDIA_PREFIX + episode + '/'
            stem = episode.lower()
            subtitled, clean, subtitles = (folder + stem + suffix for suffix in ('.mp4', '-clean.mp4', '.srt'))
            if subtitled not in media:
                continue  # The renderer is also used with subsets for local navigation checks.
            title, resources = lessons[episode]
            label = f'{episode}　{title}'
            if not first_video:
                first_video, first_label = subtitled, label + ' · 中文字幕版'
            playback = (
                link(subtitled, '播放中文字幕版', ' data-play'),
                link(clean, '播放无字幕版', ' data-play'),
                link(subtitles, '下载 SRT', ' download'),
            )
            if {subtitled, clean, subtitles} - set(media):
                raise ValueError(f'Course playback links require both MP4 files and SRT: {episode}')
            follow_along = []
            for name, target in resources:
                if target not in materials or not target.startswith(('human/', 'shared/data/public/')):
                    raise ValueError(f'Course resource is missing from the public ZIP: {episode} {target}')
                follow_along.append(link(target, name))
            for name in sorted(path for path in media if path.startswith(folder)):
                relative = name.removeprefix(folder)
                if relative.startswith('stills/'):
                    follow_along.append(link(name, relative.removeprefix('stills/')))
                if relative.startswith('figures/'):
                    follow_along.append(link(name, '科研原图 · ' + relative.removeprefix('figures/')))
                if relative.startswith('projects/') and relative.endswith('.blend'):
                    follow_along.append(link(name, relative.removeprefix('projects/')))
                    if name.removesuffix('.blend') + '.qcdata/manifest.json' in media:
                        follow_along.append('打开工程时保留相邻的同名 <code>.qcdata</code> 目录。')
                if relative == 'projects/licenses/font-notices.md':
                    follow_along.append(link(name, '工程内嵌字体的作者与许可'))
            rows.append(
                f'<li id="{episode}"><h3>{escape(label)}</h3>'
                f'<nav aria-label="{episode} 视频与字幕">{" ".join(playback)}</nav>'
                f'<details><summary>跟做资料</summary><ul>{"".join(f"<li>{item}</li>" for item in follow_along)}</ul>'
                '</details></li>'
            )
        if rows:
            sections.append(f'<section><h2>{escape(group)}</h2><ul class="lessons">{"".join(rows)}</ul></section>')
    if not first_video:
        raise ValueError('Offline playback requires at least one real lesson')
    template = read(COURSE_TEMPLATE).decode('utf-8').replace('\r\n', '\n')
    return Template(template).substitute(
        version=escape(version), first_video=quote(first_video, safe='/'), first_label=escape(first_label),
        lessons='\n'.join(sections),
    ).encode('utf-8')
