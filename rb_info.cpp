#include "rb_info.h"

#define RB_INFO_TABLE "tbl_rb_info"

const std::vector<long long> &RBInfoMgr::getCtlInfo(int roomId)
{
    std::map<int, RBInfo>::iterator i = m_ctl.find(roomId);
    if(i == m_ctl.end())
    {
        static std::vector<long long> empty;
        return empty;
    }
    return i->second.info;
}

 void RBInfoMgr::updateCtlInfo(int roomId, const std::vector<long long> &ctlInfo)
{
    bool insert = false;
    std::map<int, RBInfo>::iterator i = m_ctl.find(roomId);
    if(i == m_ctl.end())
    {
        m_ctl.insert(std::make_pair(roomId, RBInfo(ctlInfo)));
        insert = true;
    }
    else
    {
        i->second.info = ctlInfo;
        insert = false;
    }
    save(roomId, insert);
}

void RBInfoMgr::init(DBMgr *pDbMgr)
{
    m_pDbMgr = pDbMgr;
    load();
}

void RBInfoMgr::save(int roomId, bool insert)
{
    if(m_pDbMgr == NULL)
    {
        return;
    }
    std::map<int, RBInfo>::iterator i = m_ctl.find(roomId);
    if(i == m_ctl.end())
    {
        return;
    }

    QueryParam qp;
    qp.tableName = RB_INFO_TABLE;
    qp.keyFieldName = "roomId";
    qp.key = roomId;

    msgpack::sbuffer buf, data;
    msgpack::packer<msgpack::sbuffer> pack_(&buf);
	msgpack::packer<msgpack::sbuffer> pker_(&data);

    pack_.pack_map(2);
    pack_.pack(std::string("roomId"));
    pack_.pack(roomId);

    pack_.pack(std::string("data"));
	pker_.pack(i->second);
	pack_.pack(std::string(data.data(), data.size()));
  
    std::string strData(buf.data(), buf.size());
    m_pDbMgr->set_cache_redis(qp, strData);
}

void RBInfoMgr::load()
{
    if(m_pDbMgr == NULL)
    {
        return;
    }
    m_ctl.clear();

    QueryParam qp;
    qp.tableName = RB_INFO_TABLE;

    DataVector result;

    m_pDbMgr->get_cache_redis(qp, result);

    if(result.empty())
    {
        return;
    }

    for(DataVector::iterator i = result.begin(); i != result.end(); ++i)
    {
        msgpack::unpacked unpack;
        msgpack::unpack(&unpack, i->data(), i->length());
        msgpack::object obj = unpack.get();

        std::stringstream ss;
        ss<<obj;

        Json::Reader reader;
        Json::Value value;
        if(!reader.parse(ss.str(), value))
        {
            continue;
        }
        int roomId = value["roomId"].asInt();
		std::string data(value["data"].asString());
        RBInfo info;

		msgpack::unpacker unpacker;
		unpacker.reserve_buffer(data.length());
		memcpy(unpacker.buffer(), data.c_str(), data.length());
		unpacker.buffer_consumed(data.length());
		msgpack::unpacked result_;
		unpacker.next(&result_);
		result_.get().convert(&info);
        m_ctl.insert(std::make_pair(roomId, info));
    }
}
