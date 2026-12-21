#ifndef __RB_INFO_H__
#define __RB_INFO_H__

#include <vector>
#include <map>

#include "dbmgr.h"

struct RBInfo
{
    std::vector<long long> info;

    RBInfo()
    {
        info.clear();
    }

    RBInfo(const std::vector<long long> &vInfo)
    {
        info = vInfo;
    }

    MSGPACK_DEFINE(info);
};

class RBInfoMgr
{
private:
    RBInfoMgr() {}

public:
    void init(DBMgr *pDbMgr);
    ~RBInfoMgr(){}

public:
    static RBInfoMgr &getInstance()
    {
        static RBInfoMgr inst;
        return inst;
    }

public:
    const std::vector<long long> &getCtlInfo(int roomId);
    void updateCtlInfo(int roomId, const std::vector<long long> &ctlInfo);

private:
    void save(int roomId, bool insert);
    void load();

private:
    DBMgr *m_pDbMgr;
    std::map<int, RBInfo> m_ctl;
};

#endif
