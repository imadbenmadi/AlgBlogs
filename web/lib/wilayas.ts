export interface Wilaya {
  id: number;
  name: string;
  nameAr: string;
  code: string;
}

export const WILAYAS: Wilaya[] = [
  { id: 1, name: 'Adrar', nameAr: 'أدرار', code: '01' },
  { id: 2, name: 'Chlef', nameAr: 'الشلف', code: '02' },
  { id: 3, name: 'Laghouat', nameAr: 'الأغواط', code: '03' },
  { id: 4, name: 'Oum El Bouaghi', nameAr: 'أم البواقي', code: '04' },
  { id: 5, name: 'Batna', nameAr: 'باتنة', code: '05' },
  { id: 6, name: 'Béjaïa', nameAr: 'بجاية', code: '06' },
  { id: 7, name: 'Biskra', nameAr: 'بسكرة', code: '07' },
  { id: 8, name: 'Béchar', nameAr: 'بشار', code: '08' },
  { id: 9, name: 'Blida', nameAr: 'البليدة', code: '09' },
  { id: 10, name: 'Bouira', nameAr: 'البويرة', code: '10' },
  { id: 11, name: 'Tamanrasset', nameAr: 'تمنراست', code: '11' },
  { id: 12, name: 'Tébessa', nameAr: 'تبسة', code: '12' },
  { id: 13, name: 'Tlemcen', nameAr: 'تلمسان', code: '13' },
  { id: 14, name: 'Tiaret', nameAr: 'تيارت', code: '14' },
  { id: 15, name: 'Tizi Ouzou', nameAr: 'تيزي وزو', code: '15' },
  { id: 16, name: 'Alger', nameAr: 'الجزائر', code: '16' },
  { id: 17, name: 'Djelfa', nameAr: 'الجلفة', code: '17' },
  { id: 18, name: 'Jijel', nameAr: 'جيجل', code: '18' },
  { id: 19, name: 'Sétif', nameAr: 'سطيف', code: '19' },
  { id: 20, name: 'Saïda', nameAr: 'سعيدة', code: '20' },
  { id: 21, name: 'Skikda', nameAr: 'سكيكدة', code: '21' },
  { id: 22, name: 'Sidi Bel Abbès', nameAr: 'سيدي بلعباس', code: '22' },
  { id: 23, name: 'Annaba', nameAr: 'عنابة', code: '23' },
  { id: 24, name: 'Guelma', nameAr: 'قالمة', code: '24' },
  { id: 25, name: 'Constantine', nameAr: 'قسنطينة', code: '25' },
  { id: 26, name: 'Médéa', nameAr: 'المدية', code: '26' },
  { id: 27, name: 'Mostaganem', nameAr: 'مستغانم', code: '27' },
  { id: 28, name: "M'Sila", nameAr: 'المسيلة', code: '28' },
  { id: 29, name: 'Mascara', nameAr: 'معسكر', code: '29' },
  { id: 30, name: 'Ouargla', nameAr: 'ورقلة', code: '30' },
  { id: 31, name: 'Oran', nameAr: 'وهران', code: '31' },
  { id: 32, name: 'El Bayadh', nameAr: 'البيض', code: '32' },
  { id: 33, name: 'Illizi', nameAr: 'إليزي', code: '33' },
  { id: 34, name: 'Bordj Bou Arréridj', nameAr: 'برج بوعريريج', code: '34' },
  { id: 35, name: 'Boumerdès', nameAr: 'بومرداس', code: '35' },
  { id: 36, name: 'El Tarf', nameAr: 'الطارف', code: '36' },
  { id: 37, name: 'Tindouf', nameAr: 'تندوف', code: '37' },
  { id: 38, name: 'Tissemsilt', nameAr: 'تيسمسيلت', code: '38' },
  { id: 39, name: 'El Oued', nameAr: 'الوادي', code: '39' },
  { id: 40, name: 'Khenchela', nameAr: 'خنشلة', code: '40' },
  { id: 41, name: 'Souk Ahras', nameAr: 'سوق أهراس', code: '41' },
  { id: 42, name: 'Tipaza', nameAr: 'تيبازة', code: '42' },
  { id: 43, name: 'Mila', nameAr: 'ميلة', code: '43' },
  { id: 44, name: 'Aïn Defla', nameAr: 'عين الدفلى', code: '44' },
  { id: 45, name: 'Naâma', nameAr: 'النعامة', code: '45' },
  { id: 46, name: 'Aïn Témouchent', nameAr: 'عين تموشنت', code: '46' },
  { id: 47, name: 'Ghardaïa', nameAr: 'غرداية', code: '47' },
  { id: 48, name: 'Relizane', nameAr: 'غليزان', code: '48' },
  { id: 49, name: 'El M\'Ghair', nameAr: 'المغير', code: '49' },
  { id: 50, name: 'El Menia', nameAr: 'المنيعة', code: '50' },
  { id: 51, name: 'Ouled Djellal', nameAr: 'أولاد جلال', code: '51' },
  { id: 52, name: 'Bordj Badji Mokhtar', nameAr: 'برج باجي مختار', code: '52' },
  { id: 53, name: 'Béni Abbès', nameAr: 'بني عباس', code: '53' },
  { id: 54, name: 'Timimoun', nameAr: 'تيميمون', code: '54' },
  { id: 55, name: 'Touggourt', nameAr: 'تقرت', code: '55' },
  { id: 56, name: 'Djanet', nameAr: 'جانت', code: '56' },
  { id: 57, name: 'In Salah', nameAr: 'عين صالح', code: '57' },
  { id: 58, name: 'In Guezzam', nameAr: 'عين قزام', code: '58' },
];

export function getWilayaById(id: number): Wilaya | undefined {
  return WILAYAS.find(w => w.id === id);
}

export function getWilayaByName(name: string): Wilaya | undefined {
  return WILAYAS.find(w => w.name.toLowerCase() === name.toLowerCase());
}
