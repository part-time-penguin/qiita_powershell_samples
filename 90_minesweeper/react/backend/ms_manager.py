from ms_model import Field
import uuid
import random


class ms_manager:
    singleton_instance = None
    sessions = dict()

    def __new__(cls, *args, **kwargs):
        # シングルトン
        if cls.singleton_instance == None:
            cls.singleton_instance = super().__new__(cls)
        return cls.singleton_instance

    def create(self, width, hight, mine, seed_value):
        random.seed(seed_value)
        hash = str(uuid.uuid4()).replace("-", "")
        self.sessions[hash] = {
            "session": hash,
            "status": "new",
            "field": Field(width, hight, mine),
        }
        return {"session": hash}

    def get_list(self):
        session_list = list()
        for session in self.sessions.keys():
            session_list.append(session)
        return session_list

    def get_sessison(self, session):
        if not session in self.sessions:
            return {"error": "session is not found"}
        return self.sessions[session]["field"].getPublicInfo()

    def open(self, session, x, y):
        if not session in self.sessions:
            return {"error": "session is not found"}
        self.sessions[session]["field"].open(x, y)
        return self.sessions[session]["field"].getPublicInfo()

    def flag(self, session, x, y, flag):
        if not session in self.sessions:
            return {"error": "session is not found"}
        self.sessions[session]["field"].flag(x, y, bool(flag))
        return self.sessions[session]["field"].getPublicInfo()
