# -*- coding: utf-8 -*-
import os
import shutil
import subprocess
import time
import unittest
from configparser import ConfigParser  # py3
from os import environ

from installed_clients.ReadsUtilsClient import ReadsUtils
from installed_clients.WorkspaceClient import Workspace as workspaceService
from kb_fastqc.authclient import KBaseAuth as _KBaseAuth
from kb_fastqc.kb_fastqcImpl import kb_fastqc
from kb_fastqc.kb_fastqcServer import MethodContext


class kb_fastqcTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        token = environ.get('KB_AUTH_TOKEN', None)
        config_file = environ.get('KB_DEPLOYMENT_CONFIG', None)
        cls.cfg = {}
        config = ConfigParser()
        config.read(config_file)
        for nameval in config.items('kb_fastqc'):
            cls.cfg[nameval[0]] = nameval[1]
        authServiceUrl = cls.cfg.get('auth-service-url',
                "https://kbase.us/services/authorization/Sessions/Login")
        auth_client = _KBaseAuth(authServiceUrl)
        user_id = auth_client.get_user(token)
        # WARNING: don't call any logging methods on the context object,
        # it'll result in a NoneType error
        cls.ctx = MethodContext(None)
        cls.ctx.update({'token': token,
                        'user_id': user_id,
                        'provenance': [
                            {'service': 'kb_fastqc',
                             'method': 'please_never_use_it_in_production',
                             'method_params': []
                             }],
                        'authenticated': 1})
        cls.wsURL = cls.cfg['workspace-url']
        cls.wsClient = workspaceService(cls.wsURL, token=token)
        cls.serviceImpl = kb_fastqc(cls.cfg)

        #retrieve and setup test files
        local_test_fq_filename = "local_test.fastq"
        cls.local_fq_test_file1 = os.path.join(cls.cfg['scratch'], local_test_fq_filename)
        shutil.copy(os.path.join("data", local_test_fq_filename), cls.local_fq_test_file1)

        fq_filename = "interleaved.fq"
        cls.small_fq_test_file2 = os.path.join(cls.cfg['scratch'], fq_filename)
        shutil.copy(os.path.join("data", fq_filename), cls.small_fq_test_file2)

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls, 'wsName'):
            print("Test run on workspace "+cls.wsName)
            cls.wsClient.delete_workspace({'workspace': cls.wsName})
            print('Test workspace was deleted')

    def getWsClient(self):
        return self.__class__.wsClient

    def getWsName(self):
        if hasattr(self.__class__, 'wsName'):
            return self.__class__.wsName
        suffix = int(time.time() * 1000)
        wsName = "test_kb_fastqc_" + str(suffix)
        self.getWsClient().create_workspace({'workspace': wsName})
        self.__class__.wsName = wsName
        return wsName

    def getImpl(self):
        return self.__class__.serviceImpl

    def getContext(self):
        return self.__class__.ctx

    # NOTE: According to Python unittest naming rules test method names should start from 'test'.
    def test_local_fastqc(self):
        # This assumes, and apparently rightly so, that we're still in the /kb/module/test directory
        output = subprocess.check_output(["fastqc", self.local_fq_test_file1]).decode()
        self.assertTrue("Analysis complete" in output)
        pass
        
    def test_fastqc_app(self):
        # create ws, and load test reads
        wsName = self.getWsName()
        ru = ReadsUtils(os.environ['SDK_CALLBACK_URL'])
        input_file_ref = ru.upload_reads({'fwd_file': self.small_fq_test_file2,
                                          'sequencing_tech': 'tech1',
                                          'wsname': wsName,
                                          'name': 'reads1',
                                          'interleaved': 1
                                          })['obj_ref']

        input_params = {'input_ws': wsName, 'input_file_ref': input_file_ref}
        output = self.getImpl().runFastQC(self.getContext(), input_params)[0]
        self.assertIn('report_name', output)
        self.assertIn('report_ref', output)
#        pprint(output)

        report = self.getWsClient().get_objects2({'objects': [{'ref': output['report_ref']}]})['data'][0]['data']
#        pprint(report)

        self.assertIn('direct_html', report)
        self.assertIn('file_links', report)
        self.assertIn('html_links', report)
        self.assertIn('objects_created', report)
        self.assertIn('text_message', report)

    def test_fastqc_app_readsset(self):
        # create ws, load two read libraries, and bundle them into a ReadsSet
        wsName = self.getWsName()
        ru = ReadsUtils(os.environ['SDK_CALLBACK_URL'])
        ref1 = ru.upload_reads({'fwd_file': self.small_fq_test_file2,
                                'sequencing_tech': 'tech1',
                                'wsname': wsName,
                                'name': 'set_reads1',
                                'interleaved': 1
                                })['obj_ref']
        ref2 = ru.upload_reads({'fwd_file': self.local_fq_test_file1,
                                'sequencing_tech': 'tech1',
                                'wsname': wsName,
                                'name': 'set_reads2'
                                })['obj_ref']

        set_ref = self.getWsClient().save_objects({
            'workspace': wsName,
            'objects': [{
                'type': 'KBaseSets.ReadsSet',
                'name': 'readsset1',
                'data': {
                    'description': 'test reads set',
                    'items': [{'ref': ref1}, {'ref': ref2}]
                }
            }]
        })[0]
        set_ref = '{}/{}/{}'.format(set_ref[6], set_ref[0], set_ref[4])

        input_params = {'input_ws': wsName, 'input_file_ref': set_ref}
        output = self.getImpl().runFastQC(self.getContext(), input_params)[0]
        self.assertIn('report_name', output)
        self.assertIn('report_ref', output)

        report = self.getWsClient().get_objects2({'objects': [{'ref': output['report_ref']}]})['data'][0]['data']
        self.assertIn('file_links', report)
        self.assertIn('html_links', report)


