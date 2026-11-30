import copy
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from video_policy import validate_entry

ROOT = Path(__file__).resolve().parents[1]
prepare = runpy.run_path(str(ROOT/'qa/prepare-real-video.py'))['prepare']


def real_fixture():
    return json.loads((ROOT/'media/exercise-videos/manifest.json').read_text())['entries'][0]


def legacy_fixture():
    return json.loads((ROOT/'media/exercise-videos/manifest.json').read_text())['retiredEntries'][0]


class VideoReviewGateTests(unittest.TestCase):
    def test_commons_by3_requires_the_exact_original_and_independently_reviewed_licence(self):
        good=next(e for e in json.loads((ROOT/'media/exercise-videos/manifest.json').read_text())['entries'] if e['exerciseId']=='Iron_Cross')
        self.assertIn('INTERNAL REVIEW',validate_entry(good))
        for key,value in [('provider','Vimeo'),('pageId',0),('author','Unknown'),('licenseReview',{}),('sourceSha256','a'*64),('sourceBytes',1),('acquisition','unknown'),('sourceRevisionSha256','unknown')]:
            entry=copy.deepcopy(good);entry['sourceMetadataSnapshot'][key]=value
            with self.assertRaises(AssertionError):validate_entry(entry)
        for key,value in [('exerciseId','Back_Lever'),('sourcePage',good['sourcePage']+'?other'),('sourceFile','https://example.test/original.webm'),('author','Unknown')]:
            entry=copy.deepcopy(good);entry[key]=value
            with self.assertRaises(AssertionError):validate_entry(entry)
        entry=copy.deepcopy(good);entry['sourceMetadataSnapshot']['extmetadata']['License']['value']='cc-by-nc-3.0'
        with self.assertRaises(AssertionError):validate_entry(entry)

    def test_existing_clip_is_explicitly_legacy_not_a_premium_pass(self):
        entry=legacy_fixture()
        self.assertIn('NOT ACCEPTED',validate_entry(entry))

    def test_new_bytes_or_unknown_exercise_cannot_inherit_legacy_exception(self):
        for key in ['bytes','exercise','duration']:
            entry=legacy_fixture()
            if key=='bytes':
                entry['variants'][0]['sha256']='a'*64
                entry['poster']['sourceVideoSha256']='a'*64
            elif key=='exercise':entry['exerciseId']='Other'
            else:entry['variants'][0]['duration']=5
            with self.assertRaises(AssertionError):validate_entry(entry)

    def test_real_contract_requires_full_continuous_natural_movement(self):
        entry=real_fixture();self.assertIn('INTERNAL REVIEW',validate_entry(entry))
        for key,value in [('continuous',False),('naturalSpeed',False),('fullMovement',False),('synthetic',True)]:
            broken=copy.deepcopy(entry);broken['visualStandard']['motion'][key]=value
            with self.assertRaises(AssertionError):validate_entry(broken)

    def test_duration_follows_complete_movement_without_a_five_second_cap(self):
        for duration in [4.5,5.5,6.875,9.25]:
            entry=real_fixture();entry['variants'][0].update(duration=duration,frames=round(duration*24));entry['review']['framesInspected']=round(duration*24);entry['trimDuration']=duration
            self.assertIn('INTERNAL REVIEW',validate_entry(entry))
        for key,value in [('duration',0),('duration',float('nan')),('duration',6.87),('frames',119),('fps','30/1'),('audio',True),('codec','vp9'),('pixelFormat','yuv444p'),('path','media/exercise-videos/test.webm')]:
            entry=real_fixture();entry['variants'][0][key]=value
            with self.assertRaises(AssertionError):validate_entry(entry)

    def test_ai_or_unknown_origin_cannot_pass_even_with_real_licence(self):
        for origin in ['ai-image-to-video','wan3_0','unknown','animation']:
            entry=real_fixture();entry['origin']=origin
            with self.assertRaises(AssertionError):validate_entry(entry)

    def test_visual_rights_and_complete_frame_review_are_required(self):
        for key,value in [('visualConsistency',False),('jointsVisible',False),('cameraReadable',False),('noAssistance',False),('noAddedLoad',False),('rightsChecked',False),('framesInspected',164),('independentTrainer','certified-by-code'),('limitations','')]:
            entry=real_fixture();entry['review'][key]=value
            with self.assertRaises(AssertionError):validate_entry(entry)

    def test_unreviewed_or_outdated_style_cannot_pass(self):
        for key,value in [('status','pending'),('version','2.0'),('comparison',''),('reviewedOn','')]:
            entry=real_fixture();entry['visualStandard'][key]=value
            with self.assertRaises(AssertionError):validate_entry(entry)

    def test_unverified_licence_or_wrong_poster_source_cannot_pass(self):
        for key,value in [('license','Free'),('adaptationLicense','CC0'),('licenseUrl','https://example.test'),('sourceSha256','not-a-sha')]:
            entry=real_fixture();entry[key]=value
            with self.assertRaises(AssertionError):validate_entry(entry)
        entry=real_fixture();entry['poster']['sourceVideoSha256']='a'*64
        with self.assertRaises(AssertionError):validate_entry(entry)

    def test_owner_v6_policy_counts_only_new_additions_from_the_33_clip_baseline(self):
        policy=json.loads((ROOT/'media/exercise-videos/manifest.json').read_text())['productionPolicy']
        self.assertEqual((policy['version'],policy['origin'],policy['tool']),('4.1','filmed','FFmpeg'))
        self.assertIs(policy['aiGenerationAllowed'],False)
        self.assertEqual(policy['durationMode'],'complete-natural-movement');self.assertNotIn('duration',policy);self.assertNotIn('frames',policy)
        self.assertEqual(len(policy['authorizedBatch']),15)
        self.assertIn('Iron_Cross',policy['authorizedBatch'])
        self.assertEqual(policy['requestBaselineVideoCount'],33)
        self.assertEqual((policy['requestedBatchSize'],policy['deliveredBatchSize'],policy['pendingBatchSize']),(15,1,14))
        self.assertIn('14 active exercises',policy['scope']);self.assertIn('14 remain source-blocked',policy['scope'])

    def test_bounded_hls_requires_consecutive_verified_original_fragments(self):
        good=next(e for e in json.loads((ROOT/'media/exercise-videos/manifest.json').read_text())['entries'] if e['sourceMetadataSnapshot'].get('boundedSource'))
        self.assertIn('INTERNAL REVIEW',validate_entry(good))
        for key,value in [('boundedSource',False),('initSha256','unknown'),('sourceGlobalStart',True),('sourceGlobalEnd',0),('sourceFragments',[])]:
            entry=copy.deepcopy(good);entry['sourceMetadataSnapshot'][key]=value
            with self.assertRaises(AssertionError):validate_entry(entry)
        for key,value in [('globalStart',0),('duration',0),('bytes',False),('sha256','unknown')]:
            entry=copy.deepcopy(good);entry['sourceMetadataSnapshot']['sourceFragments'][1][key]=value
            with self.assertRaises(AssertionError):validate_entry(entry)
        entry=copy.deepcopy(good);entry['sourceMetadataSnapshot']['sourceFragments'][0]['downloadUrl']='https://example.test/private'
        with self.assertRaises(AssertionError):validate_entry(entry)

    def test_bounded_hls_cannot_claim_an_interval_outside_the_actual_source(self):
        good=next(e for e in json.loads((ROOT/'media/exercise-videos/manifest.json').read_text())['entries'] if e['sourceMetadataSnapshot'].get('boundedSource'))
        for start in [-1,float('nan'),99999]:
            entry=copy.deepcopy(good);entry['trimStart']=start
            with self.assertRaises(AssertionError):validate_entry(entry)
        entry=copy.deepcopy(good)
        next(s for s in entry['sourceProbe']['streams'] if s['codec_type']=='video')['duration']='99999'
        with self.assertRaises(AssertionError):validate_entry(entry)

    def test_vimeo_by3_binds_public_source_license_rendition_and_author(self):
        entries=json.loads((ROOT/'media/exercise-videos/manifest.json').read_text())['entries']
        for good in [e for e in entries if e['license']=='CC BY 3.0' and e['sourceMetadataSnapshot'].get('provider')=='Vimeo']:
            self.assertIn('INTERNAL REVIEW',validate_entry(good))
            for key,value in [('sourcePage',good['sourcePage']+'?redirect=other'),('sourcePage',good['sourcePage'].replace('vimeo.com','vimeo.com.evil.test')),('sourceFile','https://player.vimeo.com/video/999999999'),('licenseUrl','https://creativecommons.org/licenses/by-nc/3.0/'),('author','Other')]:
                entry=copy.deepcopy(good);entry[key]=value
                with self.assertRaises(AssertionError):validate_entry(entry)
            for key,value in [('publicView',False),('publicEmbed',False),('passwordLocked',True),('sourceSha256','0'*64),('sourceBytes',1),('clipId','999999999'),('provider','Other'),('acquisition','unknown')]:
                entry=copy.deepcopy(good);entry['sourceMetadataSnapshot'][key]=value
                with self.assertRaises(AssertionError):validate_entry(entry)
            if good['sourceMetadataSnapshot']['acquisition']=='public-unencrypted-hls-remux':
                entry=copy.deepcopy(good);entry['sourceMetadataSnapshot']['encrypted']=True
                with self.assertRaises(AssertionError):validate_entry(entry)

    def test_bounded_static_phase_cannot_admit_incomplete_dynamic_repetition(self):
        entries=json.loads((ROOT/'media/exercise-videos/manifest.json').read_text())['entries']
        wrist=next(e for e in entries if e['exerciseId']=='Kneeling_Forearm_Stretch')
        self.assertIs(wrist['visualStandard']['motion']['fullMovement'],False)
        self.assertIn('INTERNAL REVIEW',validate_entry(wrist))
        for id in ['Chinups','Toes_to_Bar','Tuck_Front_Lever']:
            entry=copy.deepcopy(next(e for e in entries if e['exerciseId']==id))
            entry['visualStandard']['motion'].update(fullMovement=False,phase='stretch-entry-and-hold',exitShown=False)
            entry['review']['phaseLimitation']='Not a complete movement'
            with self.assertRaises(AssertionError):validate_entry(entry)

    def test_dvids_requires_exact_official_asset_public_domain_and_mandatory_notice(self):
        good=next(e for e in json.loads((ROOT/'media/exercise-videos/manifest.json').read_text())['entries'] if e['license']=='Public domain (U.S. Government)')
        self.assertIn('INTERNAL REVIEW',validate_entry(good))
        for key,value in [('sourcePage','https://www.dvidshub.net.evil.test/video/640254/side-plank'),('sourceFile','https://example.test/stolen.mp4'),('licenseUrl','https://example.test/'),('author','Wrong')]:
            entry=copy.deepcopy(good);entry[key]=value
            with self.assertRaises(AssertionError):validate_entry(entry)
        for key,value in [('id',999),('publicDomain',False),('thirdPartyCopyrightFlag',True),('virin','unknown'),('pageSha256','wrong'),('copyrightStatement',''),('sourceFiles',[])]:
            entry=copy.deepcopy(good);entry['sourceMetadataSnapshot'][key]=value
            with self.assertRaises(AssertionError):validate_entry(entry)
        entry=copy.deepcopy(good);entry['rightsReview']['requiredNotice']='Generic credit'
        with self.assertRaises(AssertionError):validate_entry(entry)

    def test_commons_recording_requires_exact_sharealike_source_and_adaptation(self):
        good=next(e for e in json.loads((ROOT/'media/exercise-videos/manifest.json').read_text())['entries'] if e['sourcePage'].startswith('https://commons.wikimedia.org/'))
        self.assertIn('INTERNAL REVIEW',validate_entry(good))
        for key,value in [('sourcePage','https://commons.wikimedia.org.evil.test/wiki/File:Fake.gif'),('adaptationLicense','CC0'),('sourceFile','https://example.test/unknown.gif')]:
            entry=copy.deepcopy(good);entry[key]=value
            with self.assertRaises((AssertionError,KeyError)):validate_entry(entry)
        for key,value in [('LicenseShortName','CC BY 4.0'),('License','cc-by-nc-4.0'),('Restrictions','noncommercial'),('Credit','Unverified reupload')]:
            entry=copy.deepcopy(good);entry['sourceMetadataSnapshot']['extmetadata'][key]['value']=value
            with self.assertRaises(AssertionError):validate_entry(entry)

    def test_pexels_rights_are_bound_to_the_exact_published_source_and_rendition(self):
        good=next(e for e in json.loads((ROOT/'media/exercise-videos/manifest.json').read_text())['entries'] if e['license']=='Pexels')
        self.assertIn('INTERNAL REVIEW',validate_entry(good))
        mutations=[('sourcePage','https://www.pexels.com.evil.test/video/man-4742661/'),('sourcePage',good['sourcePage']+'?redirect=elsewhere'),('licenseUrl','https://www.pexels.com/license/?other'),('sourceFile','https://videos.pexels.com/video-files/999/wrong.mp4'),('origin','ai-image-to-video')]
        for key,value in mutations:
            entry=copy.deepcopy(good);entry[key]=value
            with self.assertRaises(AssertionError):validate_entry(entry)
        for key,value in [('id',999),('slug','wrong'),('license','CC0'),('published',False),('status','pending'),('author','Wrong')]:
            entry=copy.deepcopy(good);entry['sourceMetadataSnapshot'][key]=value
            with self.assertRaises(AssertionError):validate_entry(entry)
        entry=copy.deepcopy(good);entry['sourceMetadataSnapshot']['video_files']=[]
        with self.assertRaises(AssertionError):validate_entry(entry)
        entry=copy.deepcopy(good);entry['rightsReview']['useContext']='stock-resale'
        with self.assertRaises(AssertionError):validate_entry(entry)

    def test_coverr_requires_real_free_source_and_integrated_app_rights(self):
        for key in ['isAiGenerated','isPremium']:
            entry=real_fixture();entry['sourceMetadataSnapshot'][key]=True
            with self.assertRaises(AssertionError):validate_entry(entry)
        entry=real_fixture();entry['sourceMetadataSnapshot']['defaultVariant']['renditions'][0]['isPlus']=True
        with self.assertRaises(AssertionError):validate_entry(entry)
        entry=real_fixture();entry['rightsReview']['useContext']='standalone-stock-resale'
        with self.assertRaises(AssertionError):validate_entry(entry)


class RealPreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary=tempfile.TemporaryDirectory();cls.base=Path(cls.temporary.name)
        cls.original=cls.base/'synthetic-qa-pattern-not-exercise.mp4'
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=s=96x64:r=30:d=7','-f','lavfi','-i','sine=duration=7','-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac','-shortest',str(cls.original)],check=True,capture_output=True)
        cls.plan=dict(sourceSha256=hashlib.sha256(cls.original.read_bytes()).hexdigest(),sourcePage='https://example.test/local-qa-only',licenseUrl='https://example.test/local-qa-only',origin='filmed',trimStart=1,duration=5.5,maxEdge=480)

    @classmethod
    def tearDownClass(cls):cls.temporary.cleanup()

    def test_wrong_source_or_ai_declaration_refused_before_output(self):
        for key,value in [('sourceSha256','a'*64),('origin','ai-image-to-video')]:
            plan={**self.plan,key:value};output=self.base/('bad-'+key)
            with self.assertRaises(ValueError):prepare(self.original,plan,output)
            self.assertFalse(output.exists())

    def test_missing_interval_and_unsafe_crop_or_grade_refused_before_output(self):
        for i,change in enumerate([dict(trimStart=3),dict(duration=0),dict(duration=float('inf')),dict(duration=9),dict(trimStart=-1),dict(trimStart=float('nan')),dict(trimStart=True),dict(maxEdge=4096),dict(crop=dict(x=0,y=0,width=100,height=64)),dict(grade=dict(saturation=.1)),dict(grade=dict(gamma=float('inf'))),dict(filters='reverse'),dict(sourcePage='javascript:alert(1)')]):
            output=self.base/f'invalid-{i}'
            with self.assertRaises(ValueError):prepare(self.original,{**self.plan,**change},output)
            self.assertFalse(output.exists())

    def test_catalogue_output_is_refused_before_directory_creation(self):
        output=ROOT/'media/exercise-videos/never-create-this-review'
        with self.assertRaises(ValueError):prepare(self.original,self.plan,output)
        self.assertFalse(output.exists())

    def test_ai_marked_original_is_refused_without_stripping_signal(self):
        marked=self.base/'ai-marked-qa.mp4'
        subprocess.run(['ffmpeg','-v','error','-i',str(self.original),'-c','copy','-metadata','AIGC=LOCAL-QA-ONLY','-movflags','+use_metadata_tags',str(marked)],check=True,capture_output=True)
        plan={**self.plan,'sourceSha256':hashlib.sha256(marked.read_bytes()).hexdigest()};output=self.base/'ai-marked-output'
        with self.assertRaisesRegex(ValueError,'AI-marked'):prepare(marked,plan,output)
        self.assertFalse(output.exists())

    def test_actual_transcoding_is_exact_silent_faststart_and_never_accepted(self):
        output=self.base/'valid-review';report=prepare(self.original,self.plan,output)
        self.assertEqual(hashlib.sha256(self.original.read_bytes()).hexdigest(),self.plan['sourceSha256'])
        self.assertIs(report['accepted'],False);self.assertEqual(len(report['candidates']),3)
        for candidate in report['candidates']:
            self.assertEqual((candidate['duration'],candidate['frames'],candidate['fps']),(5.5,132,'24/1'))
            self.assertEqual((candidate['codec'],candidate['pixelFormat'],candidate['audio'],candidate['faststart']),('h264','yuv420p',False,True))
            self.assertGreater(candidate['ssim'],.9)
            self.assertTrue((output/f"poster-c{candidate['crf']}.jpg").exists())
        with self.assertRaises(FileExistsError):prepare(self.original,self.plan,output)

    def test_phone_rotation_preserves_display_aspect_ratio(self):
        rotated=self.base/'rotated-qa.mp4'
        options=subprocess.check_output(['ffmpeg','-hide_banner','-h','full'],stderr=subprocess.DEVNULL,text=True)
        before=['-display_rotation','90'] if '-display_rotation' in options else []
        after=[] if before else ['-metadata:s:v:0','rotate=90']
        subprocess.run(['ffmpeg','-v','error',*before,'-i',str(self.original),'-c','copy',*after,str(rotated)],check=True,capture_output=True)
        probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(rotated)]))
        self.assertTrue(any(abs(side.get('rotation',0))==90 for side in probe['streams'][0].get('side_data_list',[])))
        plan={**self.plan,'sourceSha256':hashlib.sha256(rotated.read_bytes()).hexdigest()}
        report=prepare(rotated,plan,self.base/'rotated-review')
        for candidate in report['candidates']:
            self.assertEqual((candidate['width'],candidate['height']),(64,96))
            self.assertEqual((candidate['duration'],candidate['frames']),(5.5,132))


if __name__=='__main__':unittest.main()
