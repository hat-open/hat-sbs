from hat.sbs.serializer import cserializer
from hat.sbs.serializer.common import Serializer
from hat.sbs.serializer.cserializer import CSerializer
from hat.sbs.serializer.pyserializer import PySerializer


__all__ = ['Serializer', 'CSerializer', 'PySerializer', 'DefaultSerializer']


DefaultSerializer: type[Serializer] = (CSerializer if cserializer._cserializer
                                       else PySerializer)
