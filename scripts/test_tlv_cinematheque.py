import datetime as dt
import unittest
from bs4 import BeautifulSoup
from tlv_cinematheque import collect


class CalendarTest(unittest.TestCase):
    def test_midnight_year_change_and_wrong_response_date(self):
        link = '<a class="cal_link" href="/order"><span class="time">18:00</span></a>'
        card = '<div class="box" event_id="4"><h4>A</h4><a class="details" href="/a"></a>'+link*2+'</div>'
        soup = BeautifulSoup('<section><div id="upcomingDateWrap"><span class="date-time">31.12.26</span></div>'+card+'</section>', 'html.parser')
        def fetch(day):
            return {'newDate': '2026-12-31' if day=='2027-01-03' else day, 'sliderMarkup': card}
        films = collect(soup, dt.datetime.fromisoformat('2026-12-31T22:00+02:00'), fetch)
        with self.assertRaises(RuntimeError):
            collect(soup, dt.datetime.fromisoformat('2026-12-31T22:00+02:00'), fetch, {'2027-01-03'})
        self.assertEqual(len(films), 1)
        venue = films[0]['venues'][0]
        self.assertEqual(len(venue['sessions']), 5)
        self.assertEqual(venue['schedule'], {f'2027-01-0{i}':['18:00'] for i in (1,2,4,5,6)})


if __name__ == '__main__':
    unittest.main()
