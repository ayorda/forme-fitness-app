"""Technique-first real-footage gate. Internal review is not trainer certification."""
import math
import re

LEGACY_SHA = 'e23dd1326c87bad75cd78f4ce6ffc9d352047765a24938d436bd1ee38646549b'
DVIDS_NOTICE = 'The appearance of U.S. Department of War (DoW) visual information does not imply or constitute DoW endorsement.'


def validate_entry(entry):
    assert entry.get('origin', 'filmed') == 'filmed', 'Real footage only'
    license_name = entry['license']
    assert entry['adaptationLicense'] == license_name
    if license_name == 'CC BY-SA 4.0':
        assert entry['licenseUrl'] == 'https://creativecommons.org/licenses/by-sa/4.0/'
        if entry['sourcePage'].startswith('https://commons.wikimedia.org/'):
            assert re.fullmatch(r'https://commons\.wikimedia\.org/wiki/File:[^\s?#]+', entry['sourcePage'])
            snapshot = entry['sourceMetadataSnapshot']
            assert snapshot['descriptionurl'] == entry['sourcePage']
            assert snapshot['url'] == entry['sourceFile']
            assert re.fullmatch(r'https://upload\.wikimedia\.org/wikipedia/commons/[a-f0-9]/[a-f0-9]{2}/[^\s]+\.(?:gif|webm|mp4)(?:\?utm_source=commons\.wikimedia\.org&utm_campaign=imageinfo&utm_content=original)?', entry['sourceFile'])
            metadata = snapshot['extmetadata']
            assert metadata['LicenseShortName']['value'] == 'CC BY-SA 4.0'
            assert metadata['License']['value'] == 'cc-by-sa-4.0'
            assert metadata['LicenseUrl']['value'].rstrip('/') + '/' == entry['licenseUrl']
            assert metadata['Restrictions']['value'] == ''
            assert 'Own work' in metadata['Credit']['value']
            assert snapshot['author'] == entry['author'] and entry['author']
            assert snapshot['size'] == entry['sourceBytes']
            assert entry['rightsReview']['useContext'] == 'integrated-instructional-app'
            assert entry['rightsReview']['licenseCheckedOn']
        else:
            assert entry['sourceMetadataSnapshot']['id'] == 64, 'Only the documented legacy wger exception is retained'
    elif license_name == 'CC BY 3.0' and entry['sourcePage'].startswith('https://commons.wikimedia.org/'):
        # Separate, source-specific contract; the existing Vimeo gate is unchanged.
        assert entry['exerciseId'] == 'Iron_Cross'
        assert entry['sourcePage'] == 'https://commons.wikimedia.org/wiki/File:NCAA_Men%27s_Still_Rings_(2014)_Team_Finals,_Michigan,_Coached_by_Kurt_Golder.webm'
        assert entry['licenseUrl'] == 'https://creativecommons.org/licenses/by/3.0/'
        snapshot = entry['sourceMetadataSnapshot']
        assert snapshot['provider'] == 'Wikimedia Commons' and snapshot['pageId'] == 58810733
        assert snapshot['descriptionurl'] == entry['sourcePage']
        assert snapshot['url'] == entry['sourceFile']
        assert re.fullmatch(r'https://upload\.wikimedia\.org/wikipedia/commons/c/c8/NCAA_Men%27s_Still_Rings_%282014%29_Team_Finals%2C_Michigan%2C_Coached_by_Kurt_Golder\.webm\?utm_source=commons\.wikimedia\.org&utm_campaign=imageinfo&utm_content=original', entry['sourceFile'])
        metadata = snapshot['extmetadata']
        assert metadata['LicenseShortName']['value'] == 'CC BY 3.0'
        assert metadata['License']['value'] == 'cc-by-3.0'
        assert metadata['LicenseUrl']['value'].rstrip('/') + '/' == entry['licenseUrl']
        assert metadata['Restrictions']['value'] == ''
        assert snapshot['author'] == entry['author'] == 'Jerome Poynton'
        assert snapshot['licenseReview'] == dict(status='reviewed', reviewer='Daphne Lantier', date='2017-05-19', originalVideoId='vQmEkwpinic')
        assert re.fullmatch(r'[a-f0-9]{64}', snapshot['sourceRevisionSha256'])
        assert entry['sourceSha256'] == snapshot['sourceSha256'] == '2a7bb94c1698e8984faf11448c3f3469324bcbbf4aede5cc19d0ef1236f2a337'
        assert snapshot['size'] == snapshot['sourceBytes'] == entry['sourceBytes'] == 51791523
        assert snapshot['acquisition'] == 'public-commons-original-webm'
        assert entry['rightsReview']['licenseCheckedOn'] and entry['rightsReview']['useContext'] == 'integrated-instructional-app'
        assert entry['rightsReview']['modelRelease'] and entry['rightsReview']['publisherBasis']
    elif license_name == 'CC BY 3.0':
        assert entry['licenseUrl'] == 'https://creativecommons.org/licenses/by/3.0/'
        match = re.fullmatch(r'https://vimeo\.com/(\d{6,12})', entry['sourcePage'])
        assert match, 'Canonical public Vimeo clip required'
        snapshot = entry['sourceMetadataSnapshot']
        assert snapshot['provider'] == 'Vimeo' and snapshot['clipId'] == match[1]
        assert snapshot['title'] == entry['title'] and snapshot['author'] == entry['author']
        assert entry['author'] and snapshot['licenseUrl'] == entry['licenseUrl']
        assert snapshot['publicView'] is True and snapshot['publicEmbed'] is True
        assert snapshot['passwordLocked'] is False
        assert re.fullmatch(r'[a-f0-9]{64}', snapshot['pageSha256'])
        assert snapshot['sourceSha256'] == entry['sourceSha256']
        assert snapshot['sourceBytes'] == entry['sourceBytes']
        assert entry['sourceFile'] == 'https://player.vimeo.com/video/' + match[1]
        assert snapshot['acquisition'] in ['public-progressive-mp4', 'public-unencrypted-hls-remux']
        if snapshot['acquisition'] == 'public-unencrypted-hls-remux':
            assert snapshot['encrypted'] is False
            for key in ['masterPlaylistSha256', 'mediaPlaylistSha256']:
                assert re.fullmatch(r'[a-f0-9]{64}', snapshot[key])
            if 'boundedSource' in snapshot or 'sourceFragments' in snapshot:
                assert snapshot['boundedSource'] is True
                assert re.fullmatch(r'[a-f0-9]{64}', snapshot['initSha256'])
                start, end = snapshot['sourceGlobalStart'], snapshot['sourceGlobalEnd']
                assert all(type(n) in [int, float] and math.isfinite(n) for n in [start, end])
                assert 0 <= start < end
                fragments = snapshot['sourceFragments']
                assert isinstance(fragments, list) and fragments
                cursor = start
                for fragment in fragments:
                    assert set(fragment) == {'globalStart', 'duration', 'bytes', 'sha256'}
                    offset, duration = fragment['globalStart'], fragment['duration']
                    assert all(type(n) in [int, float] and math.isfinite(n) for n in [offset, duration])
                    assert duration > 0 and abs(offset - cursor) < .000001
                    assert type(fragment['bytes']) is int and fragment['bytes'] > 0
                    assert re.fullmatch(r'[a-f0-9]{64}', fragment['sha256'])
                    cursor += duration
                assert abs(cursor - end) < .000001
                source = entry['sourceProbe']
                video = next(s for s in source['streams'] if s['codec_type'] == 'video')
                actual_duration = float(video.get('duration', source['format']['duration']))
                assert math.isfinite(actual_duration) and abs(actual_duration - (end - start)) < .002
                assert type(entry['trimStart']) in [int, float] and math.isfinite(entry['trimStart'])
                assert 0 <= entry['trimStart'] and entry['trimStart'] + entry['trimDuration'] <= actual_duration + .000001
        assert entry['rightsReview']['licenseCheckedOn']
        assert entry['rightsReview']['useContext'] == 'integrated-instructional-app'
        assert entry['rightsReview']['modelRelease'] and entry['rightsReview']['publisherBasis']
    elif license_name == 'Public domain (U.S. Government)':
        assert entry['licenseUrl'] == 'https://www.dvidshub.net/about/copyright'
        match = re.fullmatch(r'https://www\.dvidshub\.net/video/(\d+)/([a-z0-9-]+)', entry['sourcePage'])
        assert match, 'Canonical DVIDS asset page required'
        snapshot = entry['sourceMetadataSnapshot']
        assert snapshot['provider'] == 'DVIDS' and str(snapshot['id']) == match[1]
        assert snapshot['sourcePage'] == entry['sourcePage'] and snapshot['title'] == entry['title']
        assert snapshot['publicDomain'] is True and snapshot['thirdPartyCopyrightFlag'] is False
        assert snapshot['author'] == entry['author'] and snapshot['unit']
        assert re.fullmatch(r'\d{6}-[A-Z]-[A-Z0-9]{5}-\d{3}', snapshot['virin'])
        assert re.fullmatch(r'[a-f0-9]{64}', snapshot['pageSha256'])
        assert entry['sourceFile'] in snapshot['sourceFiles']
        rendition = re.fullmatch(r'https://d34w7g4gy10iej\.cloudfront\.net/video/\d{4}/(DOD_\d+)/(DOD_\d+)-\d+x\d+-\d+k\.mp4', entry['sourceFile'])
        assert rendition and rendition[1] == rendition[2] == snapshot['filename']
        assert 'identified by DVIDS' in snapshot['copyrightStatement'] and entry['licenseUrl'] in snapshot['copyrightStatement']
        assert entry['rightsReview']['requiredNotice'] == DVIDS_NOTICE
        assert entry['rightsReview']['licenseCheckedOn'] and entry['rightsReview']['useContext'] == 'integrated-instructional-app'
    elif license_name == 'Pexels':
        assert entry['licenseUrl'] == 'https://www.pexels.com/license/'
        match = re.fullmatch(r'https://www\.pexels\.com/video/([a-z0-9-]+)-(\d+)/', entry['sourcePage'])
        assert match, 'Canonical public Pexels video page required'
        snapshot = entry['sourceMetadataSnapshot']
        assert str(snapshot['id']) == match[2] and snapshot['slug'] == match[1]
        assert snapshot['license'] == 'Pexels' and snapshot['published'] is True and snapshot['status'] == 'approved'
        assert snapshot['created_at'] and snapshot['author'] == entry['author']
        assert re.fullmatch(r'https://videos\.pexels\.com/video-files/\d+/[a-zA-Z0-9_.-]+\.mp4', entry['sourceFile'])
        assert entry['sourceFile'].split('/')[4] == match[2]
        assert entry['sourceFile'] in [v['link'] for v in snapshot['video_files'] if v['file_type'] == 'video/mp4']
        assert entry['rightsReview']['licenseCheckedOn'] and entry['rightsReview']['useContext'] == 'integrated-instructional-app'
        assert entry['rightsReview']['restrictions'] and entry['rightsReview']['modelRelease']
    else:
        assert license_name == 'Coverr License'
        assert entry['licenseUrl'] == 'https://coverr.co/license'
        assert re.fullmatch(r'https://coverr\.co/videos/[a-z0-9-]+', entry['sourcePage'])
        snapshot = entry['sourceMetadataSnapshot']
        assert snapshot['isAiGenerated'] is False and snapshot['isPremium'] is False
        assert snapshot['slug'] == entry['sourcePage'].rsplit('/', 1)[1]
        assert entry['sourceFile'] in [v['url'] for v in snapshot['defaultVariant']['renditions'] if v['isPlus'] is False]
        assert entry['rightsReview']['licenseCheckedOn'] and entry['rightsReview']['useContext'] == 'integrated-instructional-app'
    assert re.fullmatch(r'[a-f0-9]{64}', entry['sourceSha256'])
    assert entry['sourceMetadata'] and entry['changes']
    poster = entry['poster']
    assert re.fullmatch(r'media/exercise-videos/[a-zA-Z0-9_-]+\.jpg', poster['path'])
    assert poster['sourceVideoSha256'] in [v['sha256'] for v in entry['variants']]
    style = entry['visualStandard']
    if style['status'] == 'legacy-not-accepted':
        assert style['version'] == '1.0'
        assert entry['exerciseId'] == 'Parallel_Bar_Dips'
        assert len(entry['variants']) == 1 and entry['variants'][0]['sha256'] == LEGACY_SHA
        assert entry['sourceMetadataSnapshot']['id'] == 64
        assert entry['variants'][0]['duration'] == 10.5
        assert style['reason'] and style['audit']
        return 'LEGACY — NOT ACCEPTED UNDER CURRENT STANDARD'
    assert style['version'] == '4.1' and style['status'] == 'accepted-internal'
    assert style['comparison'] and style['reviewedOn']
    motion = style['motion']
    assert motion['continuous'] is True and motion['naturalSpeed'] is True
    assert motion['synthetic'] is False
    if motion['fullMovement'] is not True:
        # An explicitly bounded static stretch is not a complete movement lesson.
        # Dynamic clips cannot use this exception; the visible cue is checked too.
        assert entry['exerciseId'] == 'Kneeling_Forearm_Stretch'
        assert motion['fullMovement'] is False
        assert motion['phase'] == 'stretch-entry-and-hold' and motion['exitShown'] is False
        assert entry['review']['phaseLimitation']
    review = entry['review']
    for key in ['visualConsistency', 'jointsVisible', 'cameraReadable', 'rightsChecked', 'noAssistance', 'noAddedLoad']:
        assert review[key] is True
    assert review['independentTrainer'] in ['pending', 'accepted']
    assert review['limitations'] and entry['durationReason']
    assert len(entry['variants']) == 1
    for variant in entry['variants']:
        assert variant['path'].endswith('.mp4')
        duration = variant['duration']
        assert type(duration) in [int, float] and math.isfinite(duration) and duration > 0
        assert variant['fps'] == '24/1' and variant['frames'] == round(duration * 24)
        assert abs(duration * 24 - variant['frames']) < .000001
        assert review['framesInspected'] == variant['frames']
        assert variant['audio'] is False
        assert variant['codec'] == 'h264' and variant['pixelFormat'] == 'yuv420p'
    assert entry['trimDuration'] == entry['variants'][0]['duration']
    return 'INTERNAL REVIEW — INDEPENDENT/DEVICE ACCEPTANCE SEPARATE'
